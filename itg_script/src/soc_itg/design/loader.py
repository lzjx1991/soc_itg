import yaml
import re
from pathlib import Path
from ..model import Instance, Connection, AddressRegion


_PATH = re.compile(r'[A-Za-z_][\w$]*(?:\.[A-Za-z_][\w$]*)*')
_LITERAL = re.compile(r"[1-9][0-9]*\s*'s?\s*(?:b[01xz?][01xz?_]*|o[0-7xz?][0-7xz?_]*|d(?:[0-9][0-9_]*|[xz?])|h[0-9a-fxz?][0-9a-fxz?_]*)", re.I)


def _parse_instances(instances_data):
    if not isinstance(instances_data, list):
        raise ValueError('instances must be a list')
    instances = []
    names = set()
    for item in instances_data:
        if not isinstance(item, dict) or not isinstance(item.get('name'), str):
            raise ValueError(f'Invalid instance: {item!r}')
        name = item['name'].strip()
        if not _PATH.fullmatch(name):
            raise ValueError(f'Invalid instance name: {name!r}')
        if name in names:
            raise ValueError(f'Duplicate instance name: {name}')
        names.add(name)
        children = _parse_instances(item['children']) if 'children' in item else []
        inst = Instance(name=name, vlnv=item.get('vlnv', ''), repo=item.get('repo', ''),
                        params=item.get('params', {}), children=children,
                        integrate=item.get('integrate', bool(children)))
        inst.vlnv = inst.vlnv.strip()
        inst.repo = inst.repo.strip()
        if children and not inst.integrate:
            raise ValueError(f"Instance '{name}' has children but integrate is false")
        instances.append(inst)
    return instances


def _qualify(text, prefix, *, instance=False):
    text = text.strip()
    if not instance and (text.lower() in ('none', '0', '1') or _LITERAL.fullmatch(text)):
        return text
    if not _PATH.fullmatch(text):
        raise ValueError(f'Invalid reference: {text!r}')
    return prefix + text


def _side(raw, prefix):
    if isinstance(raw, list):
        if not raw:
            raise ValueError('Empty connection list')
        return [_qualify(part, prefix) for part in raw]
    raw = raw.strip()
    if raw.startswith('{') and raw.endswith('}'):
        parts = [_qualify(part, prefix) for part in raw[1:-1].split(',')]
        return '{' + ', '.join(parts) + '}'
    return _qualify(raw, prefix)


def _connection(entry, origin, prefix):
    if isinstance(entry, str):
        match = re.fullmatch(r'\s*([^=:\[\]]+)[=:]([^=:\[\]]+)(?:\[feedthrough\s+([^\[\]]+)\])?\s*', entry)
        if not match:
            raise ValueError(f'Invalid connection syntax: {entry!r}')
        left, right, via = match.groups()
        if via is not None and not via.strip():
            raise ValueError('Empty feedthrough')
        entry = dict(a=left, b=right, feedthrough=via.split() if via else [])
    if not isinstance(entry, dict) or entry.keys() - {'a', 'b', 'driver', 'loads', 'origin', 'net', 'feedthrough'}:
        raise ValueError(f'Invalid connection: {entry!r}')
    conn = Connection(**entry)
    conn.origin = conn.origin.strip() or origin
    conn.feedthrough = [_qualify(item, prefix, instance=True) for item in conn.feedthrough]
    if 'driver' in entry or 'loads' in entry:
        if 'a' in entry or 'b' in entry or not conn.loads:
            raise ValueError('Expected driver and loads only')
        conn.driver = _qualify(conn.driver, prefix)
        conn.loads = [_qualify(item, prefix) for item in conn.loads]
    else:
        conn.a = _side(conn.a, prefix)
        conn.b = _side(conn.b, prefix)
    return conn


def _parse_connections(connections_data, origin, prefix=''):
    if not isinstance(connections_data, list):
        raise ValueError(f'{origin}: connections must be a list')
    connections = []
    for idx, entry in enumerate(connections_data):
        location = f'{origin}:{idx}'
        try:
            connections.append(_connection(entry, location, prefix))
        except ValueError as exc:
            raise ValueError(f'{location}: {exc}') from exc
    return connections


def load_soc_yaml(path):
    path_obj = Path(path)
    data = yaml.safe_load(path_obj.read_text(encoding="utf-8")) or {}
    design = data.get("design", data)
    top = design.get("name") or design.get("top") or "top"
    instances = _parse_instances(design.get("instances", []))
    origin = str(path_obj.resolve())
    connections = _parse_connections(design.get("connections", []), origin)

    address_map = [
        AddressRegion(region=r["region"], base=str(r["base"]), size=str(r["size"]))
        for r in design.get("address_map", [])
    ]
    return top, instances, connections, address_map
