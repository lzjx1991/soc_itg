from __future__ import annotations
import json
import re

from .model.soc import Connection, SoC

_NAME = r'[A-Za-z_][A-Za-z0-9_$]*'
_PATH = re.compile(rf'{_NAME}(?:\.{_NAME})*')


class MissingPortError(ValueError):
    def __init__(self, message: str, requests: list[dict]):
        super().__init__(message)
        self.requests = requests

    def to_json(self) -> str:
        return json.dumps(self.requests)


def _component(soc, name):
    comp = soc.component_of(name)
    if comp is None or not _PATH.fullmatch(name):
        raise ValueError(f'unknown instance or component: {name!r}')
    return comp


def _port(comp, name):
    matches = [p for p in comp.ports if p.name == name]
    if len(matches) > 1:
        raise ValueError(f'duplicate port {comp.vlnv}.{name}')
    return matches[0] if matches else None


def _endpoint(soc, text):
    if not isinstance(text, str):
        return None
    text = text.strip()
    if text.lower() in ('none', '0', '1') or text.startswith('{') or "'" in text:
        return None
    if '.' not in text or not _PATH.fullmatch(text):
        raise ValueError(f'malformed endpoint {text!r}')
    name, pin = text.rsplit('.', 1)
    comp = _component(soc, name)
    interfaces = [bus for bus in comp.bus_interfaces if bus.name == pin]
    if len(interfaces) > 1:
        raise ValueError(f'duplicate interface {text}')
    if interfaces:
        return name, comp, interfaces[0]
    if _port(comp, pin) is None:
        raise ValueError(f'unknown port or interface {text}')
    return None


def _mapped_ports(endpoint):
    name, comp, bus = endpoint
    if not bus.port_maps:
        raise ValueError(f'empty port map for {name}.{bus.name}')
    ports = {}
    seen = set()
    for logical, physical in sorted(bus.port_maps.items()):
        if not re.fullmatch(_NAME, logical) or not re.fullmatch(_NAME, physical):
            raise ValueError(f'invalid mapping {logical!r} -> {physical!r}')
        if physical in seen:
            raise ValueError(f'duplicate mapping to {name}.{physical}')
        seen.add(physical)
        port = _port(comp, physical)
        if port is None:
            raise ValueError(f'missing physical port {name}.{physical} for {logical}')
        ports[logical] = port
    return ports


def expand_connections(soc: SoC) -> list[Connection]:
    expanded = []
    for conn in soc.connections:
        where = conn.origin or f'{conn.a} = {conn.b}'
        try:
            if conn.driver or conn.loads:
                if conn.feedthrough or conn.a or conn.b:
                    raise ValueError('fanout cannot specify an interface route')
                expanded.append(conn)
                continue
            left = _endpoint(soc, conn.a)
            right = _endpoint(soc, conn.b)
            if left is None and right is None and not conn.feedthrough:
                expanded.append(conn)
            elif left is None or right is None:
                raise ValueError('interface route requires two bus interfaces')
            else:
                expanded.extend(_expand_bus_connection(soc, conn, left, right))
        except MissingPortError:
            raise
        except ValueError as exc:
            raise ValueError(f'{where}: {exc}') from exc
    return expanded


def _hop_ports(name, comp, stem, width, requests):
    incoming, outgoing = f'i_ft_{stem}', f'o_ft_{stem}'
    for pin, direction in ((incoming, 'in'), (outgoing, 'out')):
        port = _port(comp, pin)
        if port is None:
            requests.append(dict(instance=name, port=pin, direction=direction, width=width,
                                 assign=f'assign {outgoing} = {incoming};'))
        elif port.width != width or port.direction != direction:
            raise ValueError(f'{name}.{pin}: expected direction {direction}, width {width}; '
                             f'got {port.direction}, width {port.width}')
    return f'{name}.{incoming}', f'{name}.{outgoing}'


def _expand_bus_connection(soc, conn, left, right):
    a, _, bus_a = left
    b, _, bus_b = right
    route = [a, *conn.feedthrough, b]
    if len(set(route)) != len(route):
        raise ValueError(f'loop in route: {route}')
    hops = [(name, _component(soc, name)) for name in conn.feedthrough]
    if bus_a.bus_type != bus_b.bus_type:
        raise ValueError(f'bus type mismatch: {bus_a.bus_type} vs {bus_b.bus_type}')
    if {bus_a.mode, bus_b.mode} != {'master', 'slave'}:
        raise ValueError(f'incompatible interface modes: {bus_a.mode}, {bus_b.mode}')
    ports_a, ports_b = _mapped_ports(left), _mapped_ports(right)
    unmatched = ports_a.keys() ^ ports_b.keys()
    if unmatched:
        raise ValueError(f'unmatched logical ports: {sorted(unmatched)}')

    result, requests = [], []
    for logical, pa in ports_a.items():
        pb = ports_b[logical]
        if pa.width < 1 or pa.width != pb.width:
            raise ValueError(f'{logical}: width mismatch {pa.width} vs {pb.width}')
        # Ordinary APB clock/reset inputs are driven separately and checked after routing.
        if (not hops and (bus_a.bus_type or '').upper() == 'APB'
                and logical.upper() in ('PCLK', 'PRESETN') and pa.width == 1
                and pa.direction == pb.direction == 'in'):
            continue
        if {pa.direction, pb.direction} != {'in', 'out'}:
            raise ValueError(f'{logical}: invalid directions {pa.direction}, {pb.direction}')
        source, target = f'{a}.{pa.name}', f'{b}.{pb.name}'
        forward = pa.direction == 'out'
        if not forward:
            source, target = target, source
        # Port names identify the original interface even on the return path.
        stem = f'{a}_{bus_a.name}_{logical}'.replace('.', '_')
        for name, comp in (hops if forward else reversed(hops)):
            incoming, outgoing = _hop_ports(name, comp, stem, pa.width, requests)
            result.append(Connection(a=source, b=incoming, origin=conn.origin))
            source = outgoing
        result.append(Connection(a=source, b=target, origin=conn.origin))
    if requests:
        missing = ', '.join(f"{r['instance']}.{r['port']}" for r in requests)
        raise MissingPortError(f'{conn.origin or conn.a}: missing feedthrough ports: {missing}', requests)
    return result
