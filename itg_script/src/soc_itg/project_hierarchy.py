from __future__ import annotations
import collections
import re
from typing import Dict, List, Set, Tuple, Optional
from .model.netlist import Netlist, InstanceSpec, Net, Endpoint, PortSpec, TieBinding, Assign

def project(netlist: Netlist) -> Dict[str, Netlist]:
    class Node:
        def __init__(self, path: str, name: str):
            self.path = path
            self.name = name
            self.children: Dict[str, Node] = {}
            self.instance_spec: Optional[InstanceSpec] = None
            self.module_name: str = ""

    if all('.' not in inst.name for inst in netlist.instances):
        return {netlist.top: netlist}

    root = Node("", netlist.top)
    root.module_name = netlist.top

    nodes_by_path = {"": root}
    used_module_names = {inst.module for inst in netlist.instances}
    used_module_names.add(netlist.top)

    for inst in netlist.instances:
        parts = inst.name.split('.')
        curr = root
        for i, part in enumerate(parts):
            path = '.'.join(parts[:i+1])
            if part not in curr.children:
                curr.children[part] = Node(path, part)
                nodes_by_path[path] = curr.children[part]
            curr = curr.children[part]
        curr.instance_spec = inst
        curr.module_name = inst.module

    def assign_module_names(node):
        if not node.module_name:
            base = node.path.replace('.', '_') + "_wrapper"
            name = base
            idx = 0
            while name in used_module_names:
                name = f"{base}_{idx}"
                idx += 1
            node.module_name = name
            used_module_names.add(name)
        for child in node.children.values():
            assign_module_names(child)

    assign_module_names(root)

    net_lca: Dict[str, str] = {}
    net_ports: Dict[str, Set[str]] = collections.defaultdict(set)
    net_drivers: Dict[str, Set[str]] = collections.defaultdict(set)

    top_assign_nets = set()
    for a in netlist.assigns:
        top_assign_nets.add(a.target)
        top_assign_nets.update(re.findall(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', a.expr))

    for net in netlist.nets:
        locations = set()
        for ep in net.endpoints:
            if ep.instance == "":
                loc = ""
                if ep.direction in ("input", "in"):
                    net_drivers[net.name].add("")
            else:
                parts = ep.instance.split('.')
                loc = '.'.join(parts[:-1])
                if ep.direction in ("output", "out"):
                    net_drivers[net.name].add(loc)
            locations.add(loc)

        if net.name in top_assign_nets:
            locations.add("")

        orig_port = next((p for p in netlist.ports if p.name == net.name), None)
        if orig_port:
            locations.add("")
            if orig_port.direction in ("input", "in"):
                net_drivers[net.name].add("")

        for a in netlist.assigns:
            if a.target == net.name:
                net_drivers[net.name].add("")

        def find_lca_internal(paths):
            if not paths: return ""
            if "" in paths: return ""
            split_paths = [p.split('.') for p in paths]
            min_len = min(len(p) for p in split_paths)
            lca_parts = []
            for i in range(min_len):
                part = split_paths[0][i]
                if all(p[i] == part for p in split_paths):
                    lca_parts.append(part)
                else:
                    break
            return '.'.join(lca_parts)

        lca = find_lca_internal(list(locations))
        net_lca[net.name] = lca

        for loc in locations:
            curr_path = loc
            while curr_path != lca and curr_path:
                net_ports[net.name].add(curr_path)
                parts = curr_path.split('.')
                curr_path = '.'.join(parts[:-1]) if len(parts) > 1 else ""

    projected: Dict[str, Netlist] = {}
    for path, node in nodes_by_path.items():
        if not node.instance_spec:
            projected[node.module_name] = Netlist(top=node.module_name)

    for net in netlist.nets:
        for path in net_ports[net.name]:
            node = nodes_by_path[path]
            has_driver_inside = any(d == path or d.startswith(path + '.') for d in net_drivers[net.name])
            direction = "output" if has_driver_inside else "input"
            projected[node.module_name].ports.append(PortSpec(name=net.name, direction=direction, width=net.width))

        if net_lca[net.name] == "":
            orig_port = next((p for p in netlist.ports if p.name == net.name), None)
            if orig_port:
                top_nl = projected[root.module_name]
                if not any(p.name == orig_port.name for p in top_nl.ports):
                    top_nl.ports.append(orig_port)

    for path, node in nodes_by_path.items():
        if node.instance_spec: continue
        nl = projected[node.module_name]
        for child_name, child_node in node.children.items():
            if child_node.instance_spec:
                nl.instances.append(InstanceSpec(
                    name=child_name,
                    module=child_node.module_name,
                    ports=child_node.instance_spec.ports
                ))
            else:
                child_nl = projected[child_node.module_name]
                inst_ports = [PortSpec(name=p.name, direction=p.direction, width=p.width) for p in child_nl.ports]
                nl.instances.append(InstanceSpec(
                    name=child_name,
                    module=child_node.module_name,
                    ports=inst_ports
                ))

    for path, node in nodes_by_path.items():
        if node.instance_spec: continue
        nl = projected[node.module_name]
        for net in netlist.nets:
            is_lca = (net_lca[net.name] == path)
            has_port = (path in net_ports[net.name])
            is_top_port = (path == "" and any(p.name == net.name for p in netlist.ports))

            if is_lca or has_port or is_top_port or (path == "" and net.name in top_assign_nets):
                local_net = Net(name=net.name, width=net.width, tri_state=net.tri_state)
                for ep in net.endpoints:
                    if ep.instance == "" and path == "":
                        local_net.endpoints.append(Endpoint(instance="", port=ep.port, direction=ep.direction))
                    elif ep.instance:
                        ep_parts = ep.instance.split('.')
                        if '.'.join(ep_parts[:-1]) == path:
                            local_net.endpoints.append(Endpoint(instance=ep_parts[-1], port=ep.port, direction=ep.direction))

                for child_name, child_node in node.children.items():
                    if child_node.path in net_ports[net.name]:
                        child_port = next(p for p in projected[child_node.module_name].ports if p.name == net.name)
                        local_net.endpoints.append(Endpoint(instance=child_name, port=child_port.name, direction=child_port.direction))

                if has_port or (is_top_port and path == ""):
                    p = next((p for p in nl.ports if p.name == net.name), None)
                    if p:
                        local_net.endpoints.append(Endpoint(instance="", port=p.name, direction=p.direction))

                if local_net.endpoints or (path == "" and net.name in top_assign_nets):
                    nl.nets.append(local_net)

    for tie in netlist.ties:
        parts = tie.instance.split('.')
        parent_path = '.'.join(parts[:-1])
        node = nodes_by_path[parent_path]
        projected[node.module_name].ties.append(TieBinding(
            instance=parts[-1],
            port=tie.port,
            value=tie.value
        ))

    projected[root.module_name].assigns = netlist.assigns
    return projected
