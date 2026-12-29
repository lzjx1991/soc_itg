"""Structural checks on one projected netlist, before RTL emission."""

import re
from collections import defaultdict

from ..connectivity import APB_PORTS
from ..model.netlist import Netlist


_DIR = {'in': 'input', 'input': 'input', 'out': 'output', 'output': 'output', 'inout': 'inout'}
_APB_INPUTS = {name for name, direction, _ in APB_PORTS if direction == 'input'}
_ID = r'[a-zA-Z_][a-zA-Z0-9_$]*'
_REF = re.compile(rf'({_ID})(?:\s*\[\s*(\d+)\s*(?::\s*(\d+)\s*)?\])?')
_LITERAL = re.compile(
    r"(\d+)'s?(?:b[01xz?_]+|o[0-7xz?_]+|d[0-9xz?_]+|h[0-9a-fxz?_]+)", re.I
)


def _terms(text):
    """Flatten nested concatenations, preserving bit order."""
    text = text.strip()
    if not text.startswith('{') or not text.endswith('}'):
        yield text
        return
    depth = 0
    start = 1
    for i, char in enumerate(text[1:-1], 1):
        if char == '{':
            depth += 1
        elif char == '}':
            depth -= 1
        elif char == ',' and depth == 0:
            yield from _terms(text[start:i])
            start = i + 1
    yield from _terms(text[start:-1])


def check_netlist(netlist: Netlist) -> list[dict]:
    findings = []

    def report(code, msg, level='error'):
        findings.append({'level': level, 'code': code, 'msg': msg})

    def identifier(kind, name):
        if not re.fullmatch(_ID, name):
            report('INVALID_IDENTIFIER', f'Invalid {kind} identifier {name!r}')

    identifier('top', netlist.top)
    instances = {''}
    ports = {}
    widths = {}
    for inst in netlist.instances:
        identifier('instance', inst.name)
        identifier('module', inst.module)
        if inst.name in instances:
            report('DUPLICATE_INSTANCE', f'Duplicate instance {inst.name}')
        instances.add(inst.name)

    for owner, specs in [('', netlist.ports)] + [(i.name, i.ports) for i in netlist.instances]:
        for p in specs:
            identifier('port', p.name)
            label = f'{owner or netlist.top}.{p.name}'
            if (owner, p.name) in ports:
                report('DUPLICATE_PORT', f'Duplicate port {label}')
            if p.direction not in _DIR:
                report('INVALID_DIRECTION', f'{label}: invalid direction {p.direction!r}')
            if p.width < 1:
                report('INVALID_WIDTH', f'{label}: invalid width {p.width}')
            ports[owner, p.name] = p
            if not owner:
                widths[p.name] = p.width

    def lookup(owner, name):
        if owner not in instances:
            report('UNKNOWN_INSTANCE', f'Unknown instance {owner} for {name}')
        elif (owner, name) not in ports:
            report('UNKNOWN_PORT', f'Unknown port {owner or netlist.top}.{name}')
        return ports.get((owner, name))

    # Keep inclusive ranges so disjoint writes and reads of partial buses work.
    drivers = defaultdict(list)
    loads = []
    bound = {}
    tri = {n.name for n in netlist.nets if n.tri_state}

    def drive(name, lo, hi, source):
        for left, right, other in drivers[name]:
            if name not in tri and left <= hi and lo <= right:
                report('MULTIPLE_DRIVERS', f'{name} driven by both {other} and {source}')
                break
        drivers[name].append((lo, hi, source))

    def bind(key, source):
        if key in bound:
            report('MULTIPLE_DRIVERS', f'{key[0]}.{key[1]} bound to {bound[key]} and {source}')
        bound[key] = source

    def connect(owner, port, name, width):
        label = f'{owner or netlist.top}.{port.name}'
        direction = _DIR.get(port.direction)
        if direction == ('input' if owner else 'output'):
            bind((owner, port.name), name)
            loads.append((name, 0, width - 1, label))
        elif direction:
            drive(name, 0, width - 1, label)

    seen = {}
    sources = set()
    for net in netlist.nets:
        name = net.name
        identifier('net', name)
        if net.width < 1:
            report('INVALID_WIDTH', f'{name}: invalid width {net.width}')
        shape = (net.width, net.tri_state)
        if seen.setdefault(name, shape) != shape:
            report('DUPLICATE_NET', f'Conflicting declarations of net {name}')
        widths[name] = net.width
        for ep in net.endpoints:
            port = lookup(ep.instance, ep.port)
            if port is None:
                continue
            label = f'{ep.instance or netlist.top}.{ep.port}'
            if port.width != net.width:
                report('WIDTH_MISMATCH', f'{label} width {port.width}, {name} width {net.width}')
            if 'direction' in ep.model_fields_set and (
                ep.direction not in _DIR or _DIR[ep.direction] != _DIR.get(port.direction)
            ):
                report('DIRECTION_MISMATCH', f'{label}: {ep.direction}, declared {port.direction}')
            # Direct connections can repeat the same source net for each load.
            if _DIR.get(port.direction) == ('output' if ep.instance else 'input'):
                source = (name, ep.instance, ep.port)
                if source in sources:
                    continue
                sources.add(source)
            connect(ep.instance, port, name, net.width)

    # Top ports can also appear directly in assignments without a Net endpoint.
    explicit = {e.port for n in netlist.nets for e in n.endpoints if not e.instance}
    for p in netlist.ports:
        if p.name not in explicit:
            connect('', p, p.name, p.width)

    for tie in netlist.ties:
        port = lookup(tie.instance, tie.port)
        if port is None:
            continue
        label = f'{tie.instance}.{tie.port}'
        if not tie.instance or _DIR.get(port.direction) != 'input':
            report('DIRECTION_MISMATCH', f'Tie requires an instance input: {label}')
        if tie.value not in (0, 1):
            report('INVALID_TIE', f'{label}: invalid tie value {tie.value}')
        if port.width != 1:
            report('WIDTH_MISMATCH', f'{label} width {port.width}, tie width 1')
        bind((tie.instance, tie.port), f'tie {tie.value}')

    for (owner, name), port in ports.items():
        if owner and _DIR.get(port.direction) == 'input' and (owner, name) not in bound:
            # The builder declares APB on generated blocks before bus hookup.
            stub = owner in ('u_pinmux', 'u_top_regs') and name in _APB_INPUTS
            report('UNCONNECTED_INPUT', f'Unconnected input {owner}.{name}',
                   'warning' if stub else 'error')

    def expression_width(text, target, label):
        total = 0
        valid = True
        for term in _terms(text):
            literal = _LITERAL.fullmatch(term)
            if not target and literal and int(literal[1]) > 0:
                total += int(literal[1])
                continue
            ref = _REF.fullmatch(term)
            if not ref:
                report('INVALID_ASSIGN', f'{label}: invalid term {term!r}')
                valid = False
                continue
            name, msb, lsb = ref.groups()
            if name not in widths:
                report('UNKNOWN_NET', f'{label}: unknown net {name}')
                valid = False
                continue
            hi = int(msb) if msb else widths[name] - 1
            lo = int(lsb or msb or 0)
            if not lo <= hi < widths[name]:
                report('INVALID_SLICE', f'{label}: invalid {term} for width {widths[name]}')
                valid = False
                continue
            total += hi - lo + 1
            if target:
                drive(name, lo, hi, label)
            else:
                loads.append((name, lo, hi, label))
        return total if valid else None

    for a in netlist.assigns:
        label = f'assign {a.target} = {a.expr}'
        lhs = expression_width(a.target, True, label)
        if re.fullmatch(r"'[01xXzZ]|[+-]?\d+", a.expr.strip()):
            continue  # Unsized constants take the destination context.
        rhs = expression_width(a.expr, False, label)
        if lhs is not None and rhs is not None and lhs != rhs:
            report('WIDTH_MISMATCH', f'{label}: target width {lhs}, source width {rhs}')

    for name, lo, hi, label in loads:
        for left, right, _ in sorted(drivers[name]):
            if left > lo:
                break
            lo = max(lo, right + 1)
        if lo <= hi:
            report('UNDRIVEN_INPUT', f'{label} reads undriven {name}[{lo}]')
    return findings
