import json
from pathlib import Path

from .checkers.connectivity import _check_address, _check_instances
from .checkers.netlist import check_netlist
from .clock_bindings import with_clock_loads
from .connectivity import build_netlist
from .feedthrough import MissingPortError
from .model.netlist import Netlist
from .model.soc import SoC
from .project_hierarchy import project


def _write(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def _check_errors(findings):
    errors = [f"{f['code']}: {f['msg']}" for f in findings if f['level'] == 'error']
    if errors:
        raise ValueError('; '.join(errors))


def compile_design(root: Path, soc: SoC, pinmux, topcsr) -> dict[str, Netlist]:
    build = root / 'build'
    build.mkdir(parents=True, exist_ok=True)
    report = build / 'connection_report.json'
    requests = build / 'feedthrough_requests.json'
    findings = []
    report.unlink(missing_ok=True)
    requests.unlink(missing_ok=True)
    try:
        soc = with_clock_loads(root, soc)
        findings.extend(_check_instances(soc))
        findings.extend(_check_address(soc))
        _check_errors(findings)

        modules = project(build_netlist(soc, pinmux, topcsr))
        for name, module in modules.items():
            findings.extend(dict(f, module=name) for f in check_netlist(module))
        _check_errors(findings)
        _write(report, {
            'schema_version': 1,
            'connections': [conn.model_dump() for conn in soc.connections],
            'modules': {name: {'nets': [net.model_dump() for net in module.nets]}
                        for name, module in modules.items()},
        })
        return modules
    except Exception as exc:
        (build / 'connectivity.json').unlink(missing_ok=True)
        report.unlink(missing_ok=True)
        if not any(f['level'] == 'error' for f in findings):
            findings.append({'level': 'error', 'code': 'COMPILE_ERROR', 'msg': str(exc)})
        if isinstance(exc, MissingPortError):
            _write(requests, exc.requests)
        if isinstance(exc, ValueError):
            raise
        raise ValueError(str(exc)) from exc
    finally:
        _write(build / 'findings.json', {'schema_version': 1, 'findings': findings})
