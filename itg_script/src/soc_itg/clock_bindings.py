from __future__ import annotations
from pathlib import Path
from .model.soc import SoC, Connection
from .crg.parser import parse
from .generators.crg import _specs

def with_clock_loads(root: Path, soc: SoC) -> SoC:
    crg_dir = root / "crg"
    specs = _specs(crg_dir)
    if not specs:
        return soc

    new_soc = soc.model_copy(deep=True)

    for spec in specs:
        model = parse(str(spec))
        has_loads = any(clk.loads for clk in model.clocks)

        candidates = []
        for inst in new_soc.instances:
            parts = inst.vlnv.split(":")
            if len(parts) >= 3 and parts[2] == model.module:
                candidates.append(inst)

        if not candidates:
            if has_loads:
                raise ValueError(f"No matching CRG instance for module '{model.module}' (required by LOADS in {spec}).")
            continue

        if model.crg_instance:
            crg_inst = next((c for c in candidates if c.name == model.crg_instance), None)
            if crg_inst is None:
                raise ValueError(f"Explicit CRG_INSTANCE '{model.crg_instance}' not found among candidates for '{model.module}'.")
        elif len(candidates) > 1:
            if not has_loads:
                continue
            raise ValueError(f"Ambiguous CRG instances for module '{model.module}': {[c.name for c in candidates]}. "
                             "Explicit CRG_INSTANCE disambiguation required.")
        else:
            crg_inst = candidates[0]

        for clk in model.clocks:
            if not clk.loads:
                continue

            if not clk.exported:
                raise ValueError(f"Clock '{clk.name}' in {spec} {clk.loc} is not exported but has LOADS defined.")

            driver_path = f"{crg_inst.name}.{clk.name}"
            comp_crg = new_soc.component_of(crg_inst.name)
            port_crg = comp_crg.port(clk.name) if comp_crg else None
            if port_crg is None:
                raise ValueError(f"Driver port '{clk.name}' not found on CRG instance '{crg_inst.name}'.")
            if port_crg.direction != "out":
                raise ValueError(f"Driver port '{driver_path}' is not an output.")
            if port_crg.width != 1:
                raise ValueError(f"Driver port '{driver_path}' is not scalar.")

            valid_loads = []
            for load in clk.loads:
                inst_name, port_name = _split_path(load)
                target_inst = new_soc.instance(inst_name)
                if target_inst is None:
                    raise ValueError(f"Target instance '{inst_name}' for clock load '{load}' not found in SoC.")

                comp = new_soc.component_of(inst_name)
                if comp is None:
                    raise ValueError(f"Component for instance '{inst_name}' not found.")

                port = comp.port(port_name)
                if port is None:
                    raise ValueError(f"Port '{port_name}' not found on instance '{inst_name}' (load: {load}).")

                if port.direction != "in":
                    raise ValueError(f"Target port '{load}' is not an input (direction: {port.direction}).")

                if port.width != 1:
                    raise ValueError(f"Target port '{load}' is not scalar (width: {port.width}).")

                valid_loads.append(load)

            if valid_loads:
                origin = f"{spec}:{clk.loc}"

                conn = Connection(
                    driver=driver_path,
                    loads=valid_loads,
                    origin=origin
                )
                new_soc.connections.append(conn)

    return new_soc

def _split_path(path: str) -> tuple[str, str]:
    if "." not in path:
        raise ValueError(f"Invalid load path '{path}': must be 'instance.port'")
    return tuple(path.rsplit(".", 1))
