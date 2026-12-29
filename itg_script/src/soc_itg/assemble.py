import json
from pathlib import Path
from .model import SoC
from .design.loader import _parse_connections, _parse_instances, load_soc_yaml
from .workspace import find_workspace, load_workspace


def _load_ipdb(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _validate_references(soc, names):
    for conn in soc.connections:
        for via in conn.feedthrough:
            if via not in names:
                raise ValueError(f'{conn.origin}: unknown feedthrough instance {via}')
        sides = [conn.driver, conn.loads] if conn.driver else [conn.a, conn.b]
        for side in sides:
            parts = side if isinstance(side, list) else side.strip('{}').split(',')
            for part in parts:
                owner, _, pin = part.strip().rpartition('.')
                if not owner:  # Constant, none, or a design boundary port.
                    continue
                if owner not in names:
                    raise ValueError(f'{conn.origin}: unknown instance {owner}')
                comp = soc.component_of(owner)
                if comp and (comp.ports or comp.bus_interfaces) and not (comp.port(pin) or comp.bus_if(pin)):
                    raise ValueError(f'{conn.origin}: unknown port or interface {owner}.{pin}')


def assemble(ipdb_path, soc_yaml_path, out_path):
    components = _load_ipdb(ipdb_path).get('components', {})
    top, instances, connections, address_map = load_soc_yaml(soc_yaml_path)
    root = Path(soc_yaml_path).resolve().parent
    ws_root = find_workspace(root)
    ws = load_workspace(ws_root) if ws_root else None
    used = {}
    register_models = {}
    flat_instances = []
    names = set()

    def collect(items, prefix, ancestors):
        for inst in items:
            name = prefix + inst.name
            if name in names:
                raise ValueError(f'Duplicate instance name: {name}')
            names.add(name)
            if inst.children:
                collect(inst.children, name + '.', ancestors)
                continue

            repo = None
            if inst.repo:
                repo = ws.repo(inst.repo) if ws else None
                if repo is None:
                    raise ValueError(f'{name}: unknown repo {inst.repo}')
                if inst.vlnv and repo.vlnv and inst.vlnv != repo.vlnv:
                    raise ValueError(f'{name}: VLNV does not match repo {inst.repo}')
            elif inst.integrate and ws and inst.vlnv:
                repo = ws.resolve(inst.vlnv)

            if inst.integrate and repo and repo.soc is not None:
                path = repo.path.resolve()
                if path in ancestors:
                    raise RuntimeError(f'Recursion cycle detected at {name}: {path}')
                design = repo.soc.get('design', repo.soc)
                children = _parse_instances(design.get('instances', []))
                if not children:
                    raise ValueError(f'{name}: empty integrated design in {path}')
                connections.extend(_parse_connections(design.get('connections', []),
                                                      str(path / 'soc.yaml'), name + '.'))
                collect(children, name + '.', ancestors | {path})
                continue

            vlnv = inst.vlnv or (repo.vlnv if repo else None)
            if not vlnv:
                raise ValueError(f"Leaf instance '{name}' must have a vlnv")
            if vlnv not in components:
                raise KeyError(f"Instance '{name}' references unknown vlnv '{vlnv}'")
            used[vlnv] = components[vlnv]
            register_models[name] = components[vlnv].get('memory_maps', [])
            flat_instances.append(inst.model_copy(update={'name': name, 'vlnv': vlnv}))

    collect(instances, '', {root})
    soc = SoC(top=top, instances=flat_instances, components=used, connections=connections,
              address_map=address_map, register_models=register_models)
    _validate_references(soc, names)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(soc.model_dump_json(indent=2), encoding='utf-8')
    return soc
