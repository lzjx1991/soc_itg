"""Lower expanded port connections, sharing one wire per driving port."""
import re
from dataclasses import dataclass

from .model import Connection, SoC
from .model.netlist import Assign, Endpoint, Net, Netlist, TieBinding


@dataclass(frozen=True)
class _Term:
    text: str
    width: int
    direction: str
    key: tuple[str, str] | None = None  # literals have no endpoint

    def endpoint(self):
        inst, port = self.key
        return Endpoint(instance=inst, port=port, direction=self.direction)


def _term(soc, text):
    text = text.strip()
    if text.lower() == 'none':
        return _Term(text, 0, 'open')
    if text in ('0', '1'):
        text = "1'b" + text
    if "'" in text:
        match = re.fullmatch(r"([1-9][0-9]*)\s*'([sS]?)([bBoOdDhH])\s*([0-9a-fA-FxXzZ?][0-9a-fA-FxXzZ?_]*)", text)
        if not match:
            raise ValueError(f'invalid sized constant {text!r}')
        size, signed, base, digits = match.groups()
        radix = {'b': 2, 'o': 8, 'd': 10, 'h': 16}[base.lower()]
        value = digits.replace('_', '').lower()
        if radix == 10 and not (value.isdigit() or value in ('x', 'z', '?')):
            raise ValueError(f'invalid decimal constant {text}')
        numeric = re.sub('[xz?]', '0', value)
        if int(numeric, radix).bit_length() > int(size):
            raise ValueError(f'constant exceeds declared width: {text}')
        return _Term(f"{size}'{signed}{base}{digits}", int(size), 'out')
    if '.' not in text or any(c in text for c in '{},'):
        raise ValueError(f'invalid endpoint {text!r}')
    inst, pin = text.rsplit('.', 1)
    comp = soc.component_of(inst)
    if comp is None:
        raise ValueError(f'unknown instance or component: {inst}')
    port = comp.port(pin)
    if port is None:
        raise ValueError(f'unknown port: {text}')
    if port.width <= 0:
        raise ValueError(f'invalid port width: {text}')
    return _Term(text, port.width, port.direction, (inst, pin))


def _side(soc, raw, *, legacy_lsb=True):
    # Normalize both syntaxes to MSB first before inferring direction.
    if isinstance(raw, list):
        parts = raw[::-1] if legacy_lsb else raw
    else:
        raw = raw.strip()
        parts = raw[1:-1].split(',') if raw.startswith('{') and raw.endswith('}') else [raw]
    terms = [_term(soc, part) for part in parts]
    if not terms or len({t.direction for t in terms}) != 1:
        raise ValueError('empty group or mixed directions')
    if len(terms) > 1 and terms[0].direction == 'open':
        raise ValueError('none must stand alone')
    return terms


class _Router:
    def __init__(self, netlist):
        self.nl = netlist
        self.names = {n.name for n in netlist.nets} | {i.name for i in netlist.instances}
        self.drivers = {}
        self.direct_sources = {}
        self.used = set()

    def wire(self, name, width, endpoints):
        stem = re.sub('[^a-zA-Z0-9_]', '_', name).lower()
        if stem[0].isdigit():
            stem = '_' + stem
        name = stem
        suffix = 1
        while name in self.names:
            name = f'{stem}_{suffix}'
            suffix += 1
        self.names.add(name)
        net = Net(name=name, width=width, endpoints=endpoints)
        self.nl.nets.append(net)
        return net

    def claim(self, term):
        if term.key is None or term.key in self.used:
            raise ValueError(f'invalid or conflicting binding: {term.text}')
        self.used.add(term.key)

    def source(self, term):
        if term.key is None:
            return term.text
        if term.key not in self.drivers:
            self.claim(term)
            self.drivers[term.key] = self.wire(term.text, term.width, [term.endpoint()])
        return self.drivers[term.key].name

    def connect(self, left, right, fanout=False):
        if not fanout and (right[0].direction == 'out' or left[0].direction == 'in'):
            left, right = right, left
        if not fanout and 'open' in (left[0].direction, right[0].direction):
            for term in (right if left[0].direction == 'open' else left):
                self.claim(term)
            return
        if left[0].direction != 'out' or right[0].direction != 'in':
            raise ValueError('expected an output driver and input loads')
        width = sum(t.width for t in left)
        broadcast = all(t.width == width for t in right)
        if not broadcast and (fanout or sum(t.width for t in right) != width):
            raise ValueError(f'width mismatch: driver {width}, loads {[t.width for t in right]}')
        if broadcast and len(left) == 1 and left[0].key is not None:
            # Merge across records only; repeated loads within a group are invalid.
            if len({t.key for t in right}) != len(right):
                raise ValueError('duplicate load in connection')
            source = left[0].key
            right = [t for t in right if self.direct_sources.get(t.key) != source]
            for load in right:
                self.direct_sources[load.key] = source
        for load in right:
            self.claim(load)

        parts = [self.source(t) for t in left]
        expr = parts[0] if len(parts) == 1 else '{' + ', '.join(parts) + '}'
        driver = self.drivers.get(left[0].key) if len(left) == 1 else None
        if broadcast and driver is not None:
            driver.endpoints.extend(t.endpoint() for t in right)
            return
        if broadcast and expr.lower() in ("1'b0", "1'b1"):
            for load in right:
                inst, pin = load.key
                self.nl.ties.append(TieBinding(instance=inst, port=pin, value=int(expr[-1])))
            return
        # Verilog requires a named vector for part-selects on an expression.
        if not broadcast and driver is None:
            vector = self.wire('route_vector', width, [])
            self.nl.assigns.append(Assign(target=vector.name, expr=expr))
            expr = vector.name
        high = width - 1
        for load in right:
            target = self.wire(load.text, load.width, [load.endpoint()])
            rhs = expr
            if not broadcast:
                low = high - load.width + 1
                rhs = f'{expr}[{high}:{low}]' if high != low else f'{expr}[{low}]'
                high = low - 1
            self.nl.assigns.append(Assign(target=target.name, expr=rhs))


def lower_connections(soc: SoC, connections: list[Connection], netlist: Netlist):
    router = _Router(netlist)
    for conn in connections:
        try:
            if conn.driver or conn.loads:
                if conn.a or conn.b or not conn.driver or not conn.loads:
                    raise ValueError('expected driver and loads only')
                loads = _side(soc, conn.loads, legacy_lsb=False)
                router.connect([_term(soc, conn.driver)], loads, fanout=True)
            else:
                router.connect(_side(soc, conn.a), _side(soc, conn.b))
        except ValueError as exc:
            where = conn.origin or str(conn)
            raise ValueError(f'{where}: {exc}') from exc
    return router.used
