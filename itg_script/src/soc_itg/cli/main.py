import argparse
import json
import shutil
import sys
from pathlib import Path

from .. import __version__, SCHEMA_VERSION
from ..ipxact import read_component
from ..assemble import assemble
from ..pipeline import compile_design
from ..model import SoC, MemoryMap
from ..generators.top_rtl import generate_top_rtl
from ..generators.csr import generate_csr_header
from ..workspace import find_workspace, load_workspace, current_repo, load_repo
from ..generators.filelist import generate_filelists
from ..create import create_project
from ..pinmux import read_pinmux, validate as validate_pinmux, merge as merge_pinmux
from ..pinmux.model import Pinmux as PinmuxModel
from ..pinmux.registers import build_registers
from ..generators.regblock import generate_regblock
from ..generators.pinmux import generate_pinmux
from ..generators.crg import process_crg
from ..generators.netlist_emit import emit_netlist
from ..connectivity import build_netlist
from ..model.netlist import Netlist
from ..model.topcsr import TopCSR
from ..topcsr import read_topcsr, merge as merge_topcsr


def _paths(project):
    root = Path(project).resolve()
    return {
        "root": root,
        "ip": root / "ip",
        "ipdb": root / "build" / "ipdb.json",
        "soc_yaml": root / "soc.yaml",
        "soc": root / "build" / "soc.json",
        "findings": root / "build" / "findings.json",
        "generated": root / "generated",
    }


def _san(name):
    return "".join(c.lower() if c.isalnum() else "_" for c in name)


def _merge_memory_maps(mem_maps):
    registers = []
    for mm in mem_maps:
        registers.extend(mm.registers)
    return MemoryMap(name="merged", registers=registers)


def _build_connectivity(paths):
    soc = SoC.model_validate_json(paths["soc"].read_text(encoding="utf-8"))
    pm_path = paths["root"] / "build" / "pinmux.json"
    pinmux = PinmuxModel.model_validate_json(pm_path.read_text(encoding="utf-8")) if pm_path.exists() else None
    tc_path = paths["root"] / "build" / "topcsr.json"
    topcsr = TopCSR.model_validate_json(tc_path.read_text(encoding="utf-8")) if tc_path.exists() else None
    netlists = compile_design(paths["root"], soc, pinmux, topcsr)
    top_nl = netlists.get(soc.top)
    if not top_nl:
        raise ValueError(f"top netlist '{soc.top}' not found in compile results")
    out = paths["root"] / "build" / "connectivity.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(top_nl.model_dump_json(indent=2), encoding="utf-8")
    return top_nl


def cmd_connect(args):
    paths = _paths(args.project)
    try:
        netlist = _build_connectivity(paths)
        print(f"[connect] ports={len(netlist.ports)} instances={len(netlist.instances)} nets={len(netlist.nets)} -> {paths['root'] / 'build' / 'connectivity.json'}")
    except Exception as exc:
        print(f"[connect] failed: {exc}")
        return 1
    return 0


def cmd_parse(args):
    paths = _paths(args.project)
    components = {}
    files = []
    search = []
    if paths["ip"].exists():
        search.append(paths["ip"])
    local_ipxact = paths["root"] / "ipxact"
    if local_ipxact.exists():
        search.append(local_ipxact)
    ws_root = find_workspace(paths["root"])
    if ws_root is not None:
        ws = load_workspace(ws_root)
        for repo in ws.repos.values():
            if repo.ipxact_dir.exists():
                search.append(repo.ipxact_dir)
    for directory in search:
        files.extend(sorted(directory.rglob("*.xml")))
    files = sorted(set(files))
    for f in files:
        comp = read_component(f)
        components[comp.vlnv] = json.loads(comp.model_dump_json())
    paths["ipdb"].parent.mkdir(parents=True, exist_ok=True)
    payload = {"schema_version": SCHEMA_VERSION, "tool_version": __version__, "components": components}
    paths["ipdb"].write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[parse] {len(files)} IP-XACT file(s) -> {paths['ipdb']}")
    return 0


def cmd_assemble(args):
    paths = _paths(args.project)
    assemble(str(paths["ipdb"]), str(paths["soc_yaml"]), str(paths["soc"]))
    print(f"[assemble] -> {paths['soc']}")
    return 0


def cmd_check(args):
    paths = _paths(args.project)
    soc_path = paths["soc"]
    if not soc_path.exists():
        print(f"[check] error: {soc_path} not found")
        return 1
    soc = SoC.model_validate_json(soc_path.read_text(encoding="utf-8"))

    pm_path = paths["root"] / "build" / "pinmux.json"
    pinmux = PinmuxModel.model_validate_json(pm_path.read_text(encoding="utf-8")) if pm_path.exists() else None
    tc_path = paths["root"] / "build" / "topcsr.json"
    topcsr = TopCSR.model_validate_json(tc_path.read_text(encoding="utf-8")) if tc_path.exists() else None

    try:
        compile_design(paths["root"], soc, pinmux, topcsr)
    except ValueError as exc:
        print(f"[check] compile failed: {exc}")
        return 1
    except Exception as exc:
        print(f"[check] unexpected error: {exc}")
        return 1

    findings_path = paths["findings"]
    if findings_path.exists():
        data = json.loads(findings_path.read_text(encoding="utf-8"))
        findings = data.get("findings", [])
        for f in findings:
            print(f"  [{f['level']}] {f['code']}: {f['msg']}")
        errors = [f for f in findings if f["level"] == "error"]
        print(f"[check] {len(findings)} finding(s), {len(errors)} error(s)")
        if errors:
            return 1

    return 0


def cmd_generate(args):
    paths = _paths(args.project)
    soc_path = paths["soc"]
    if not soc_path.exists():
        print(f"[generate] error: {soc_path} not found")
        return 1
    soc = SoC.model_validate_json(soc_path.read_text(encoding="utf-8"))

    pm_path = paths["root"] / "build" / "pinmux.json"
    pinmux = PinmuxModel.model_validate_json(pm_path.read_text(encoding="utf-8")) if pm_path.exists() else None
    tc_path = paths["root"] / "build" / "topcsr.json"
    topcsr = TopCSR.model_validate_json(tc_path.read_text(encoding="utf-8")) if tc_path.exists() else None

    try:
        netlists = compile_design(paths["root"], soc, pinmux, topcsr)
        conn_path = paths["root"] / "build" / "connectivity.json"
        conn_path.parent.mkdir(parents=True, exist_ok=True)
        top_nl = netlists.get(soc.top)
        if top_nl:
            conn_path.write_text(top_nl.model_dump_json(indent=2), encoding="utf-8")

        gen = getattr(args, "gen", "all") or "all"
        generated = paths["generated"]
        rtl = generated / "rtl"
        made = []
        if gen in ("top", "csr", "pinmux", "all"):
            rtl.mkdir(parents=True, exist_ok=True)
        if gen in ("top", "all"):
            for name, nl in netlists.items():
                target = rtl / f"{name}.v"
                target.write_text(emit_netlist(nl), encoding="utf-8")
                made.append(target)
    except Exception as exc:
        print(f"[generate] compile failed: {exc}")
        return 1

    if gen in ("csr", "all"):
        csr_dir = generated / "csr"
        csr_dir.mkdir(parents=True, exist_ok=True)
        header = csr_dir / f"{soc.top}_csr.h"
        header.write_text(generate_csr_header(soc), encoding="utf-8")
        made.append(header)
        for inst in soc.instances:
            mem_maps = soc.register_models.get(inst.name) or []
            if not mem_maps:
                continue
            merged = _merge_memory_maps(mem_maps)
            if not merged.registers:
                continue
            target = rtl / f"{_san(inst.name)}_regs.v"
            target.write_text(generate_regblock(f"{_san(inst.name)}_regs", merged), encoding="utf-8")
            made.append(target)
        tc_path = paths["root"] / "build" / "topcsr.json"
        if tc_path.exists():
            topcsr = TopCSR.model_validate_json(tc_path.read_text(encoding="utf-8"))
            if topcsr.memory_map.registers:
                target = rtl / f"{soc.top}_top_regs.v"
                target.write_text(generate_regblock(f"{soc.top}_top_regs", topcsr.memory_map), encoding="utf-8")
                made.append(target)
    if gen in ("pinmux", "all"):
        pm_path = paths["root"] / "build" / "pinmux.json"
        if pm_path.exists():
            pm = PinmuxModel.model_validate_json(pm_path.read_text(encoding="utf-8"))
            reg_map, cfg_meta = build_registers(pm)
            reg_target = rtl / f"{soc.top}_pinmux_regs.v"
            reg_target.write_text(generate_regblock(f"{soc.top}_pinmux_regs", reg_map), encoding="utf-8")
            made.append(reg_target)
            pm_target = rtl / f"{soc.top}_pinmux.v"
            pm_target.write_text(generate_pinmux(soc, pm, reg_map, cfg_meta), encoding="utf-8")
            made.append(pm_target)
        else:
            print("[generate] skip pinmux: build/pinmux.json not found (run 'soc-itg pinmux' first)")
    if gen in ("sdc", "all"):
        from ..generators.sdc import merge_sdc
        made.append(merge_sdc(load_repo(paths["root"])))
    if gen in ("ral", "all"):
        from ..generators.ral import generate_ral
        d = generated / "ral"
        d.mkdir(parents=True, exist_ok=True)
        target = d / f"{soc.top}_ral.sv"
        target.write_text(generate_ral(soc), encoding="utf-8")
        made.append(target)
    if gen in ("docs", "all"):
        from ..generators.regdoc import generate_regdoc
        d = generated / "docs"
        d.mkdir(parents=True, exist_ok=True)
        target = d / f"{soc.top}_regmap.md"
        target.write_text(generate_regdoc(soc), encoding="utf-8")
        made.append(target)
    if gen in ("verify", "all"):
        nl_path = paths["root"] / "build" / "connectivity.json"
        if nl_path.exists():
            from ..generators.verify import generate_tb
            netlist = Netlist.model_validate_json(nl_path.read_text(encoding="utf-8"))
            d = generated / "verify"
            d.mkdir(parents=True, exist_ok=True)
            target = d / f"tb_{soc.top}.sv"
            target.write_text(generate_tb(netlist), encoding="utf-8")
            made.append(target)
    for m in made:
        print(f"[generate] -> {m}")
    return 0


def cmd_flow(args):
    paths = _paths(args.project)
    repo = load_repo(paths["root"])
    from ..flow import plan_flow, flow_command
    tops = set(args.top.split(",")) if getattr(args, "top", None) else None
    plans = plan_flow(repo, args.tool, tops)
    if not plans:
        print(f"[flow] no tasks for {args.tool}")
        return 0
    for task in plans:
        print(f"[flow] (dry-run) {flow_command(args.tool, task)}")
    return 0


def cmd_open(args):
    tool = getattr(args, "command", "")
    paths = _paths(args.project)
    repo = load_repo(paths["root"])
    ws_root = find_workspace(repo.path)
    ws = load_workspace(ws_root) if ws_root is not None else None
    from ..workspace import workspace_dir_of
    from ..flow import gather_filelist, eda_dir_of
    workspace_dir_of(repo.path)
    merged = gather_filelist(repo, ws, tool)
    task_dir = eda_dir_of(repo) / repo.name / tool
    task_dir.mkdir(parents=True, exist_ok=True)
    target = task_dir / "filelist.f"
    lines = [f"+incdir+{d}" for d in merged["incdirs"]] + [f"+define+{d}" for d in merged["defines"]] + merged["files"]
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[{tool}] {len(merged['files'])} file(s) -> {target}")
    if tool == "vcs" and not getattr(args, "no_run", False):
        return _run_vcs(task_dir, args.top or [])
    if tool == "verdi":
        if getattr(args, "com", False):
            rc = _verdi_compile(task_dir, args.top or [])
            if rc:
                return rc
        if not getattr(args, "no_run", False):
            return _launch_verdi(task_dir, args.top or [])
    return 0


def _verdi_compile(task_dir, tops):
    import shutil
    import subprocess
    verdi = shutil.which("verdi")
    if verdi is None:
        print("[verdi] 未找到 verdi 可执行文件(先 source env.sh / module load verdi);filelist.f 已生成")
        return 1
    cmd = [verdi, "-batch", "-nologo", "-sv", "-f", "filelist.f"]
    if tops:
        cmd += ["-top", tops[0]]
    print(f"[verdi] 编译: {' '.join(cmd)}  (cwd={task_dir})")
    rc = subprocess.call(cmd, cwd=task_dir)
    log = task_dir / "verdiLog" / "compiler.log"
    errors = 0
    if log.exists():
        errors = sum(1 for line in log.read_text(errors="ignore").splitlines() if line.startswith("*Error*"))
    if rc == 0 and errors == 0:
        print(f"[verdi] 编译完成(0 error),日志 {log}")
        return 0
    print(f"[verdi] 编译失败(rc={rc}, {errors} error),详见 {log}")
    return rc or 1


def _run_vcs(task_dir, tops):
    import shutil
    import subprocess
    vcs = shutil.which("vcs")
    if vcs is None:
        print("[vcs] 未找到 vcs 可执行文件(先 source env.sh / module load vcs);filelist.f 已生成")
        return 0
    cmd = [vcs, "-full64", "-sverilog", "-timescale=1ns/1ps", "-f", "filelist.f"]
    if tops:
        cmd += ["-top", tops[0]]
    cmd += ["-l", "comp.log", "-o", "simv"]
    simv = task_dir / "simv"
    if simv.exists():
        simv.unlink()
    print(f"[vcs] 编译: {' '.join(cmd)}  (cwd={task_dir})")
    rc = subprocess.call(cmd, cwd=task_dir)
    if rc == 0 and simv.exists():
        print(f"[vcs] 编译成功 -> {simv}")
        return 0
    print(f"[vcs] 编译失败(rc={rc}),详见 {task_dir / 'comp.log'}")
    return rc or 1


def _launch_verdi(task_dir, tops):
    import os
    import shutil
    import subprocess
    verdi = shutil.which("verdi")
    if verdi is None:
        print("[verdi] 未找到 verdi 可执行文件(先 source env.sh / module load verdi);filelist.f 已生成")
        return 0
    if not os.environ.get("DISPLAY"):
        print(f"[verdi] 无 DISPLAY,无法打开 GUI。手动打开: cd {task_dir} && verdi -f filelist.f")
        return 0
    cmd = [verdi, "-sv", "-f", "filelist.f"]
    if tops:
        cmd += ["-top", tops[0]]
    with open(task_dir / "verdi.log", "w") as log:
        subprocess.Popen(cmd, cwd=task_dir, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    print(f"[verdi] 已启动: {' '.join(cmd)}  (cwd={task_dir}, log=verdi.log)")
    return 0


def cmd_set(args):
    if args.key.upper() != "DIR":
        print("usage: soc-itg set DIR <path>")
        return 2
    import yaml
    path = Path(args.value).expanduser().resolve()
    path.mkdir(parents=True, exist_ok=True)
    ws_root = find_workspace(Path.cwd().resolve())
    if ws_root is None:
        print("not in a workspace (no workspace.yaml found upward)")
        return 2
    wsfile = Path(ws_root) / "workspace.yaml"
    data = yaml.safe_load(wsfile.read_text(encoding="utf-8")) or {}
    data["eda_dir"] = str(path)
    wsfile.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    print(f"[set] EDA DIR = {path} -> {wsfile}")
    return 0


def cmd_itg(args):
    from ..integrate import plan_integration
    paths = _paths(args.project)
    ws, repo, repos = plan_integration(paths["root"])
    stages = [cmd_parse, cmd_assemble, cmd_pinmux, cmd_topcsr, cmd_crg, cmd_check, cmd_connect, cmd_generate, cmd_filelist]
    original = args.project
    try:
        for target in repos:
            print(f"[itg] integrate '{target.name}'")
            args.project = str(target.path)
            for step in stages:
                try:
                    rc = step(args)
                except Exception as exc:
                    print(f"[itg] error {step.__name__}@{target.name}: {exc}")
                    return 1
                if rc:
                    return rc
        return 0
    finally:
        args.project = original


def cmd_ipgen(args):
    paths = _paths(args.project)
    repo = load_repo(paths["root"])
    from ..generators.ipgen import ipgen
    out = ipgen(repo, name=args.top, regs=args.regs, vlnv=args.vlnv)
    print(f"[ipgen] -> {out}")
    return 0


def cmd_build(args):
    rc = cmd_parse(args)
    if rc:
        return rc
    rc = cmd_assemble(args)
    if rc:
        return rc
    rc = cmd_check(args)
    if rc and getattr(args, "fail_on_error", False):
        return rc
    return cmd_generate(args)


def cmd_pinmux(args):
    paths = _paths(args.project)
    repo = load_repo(paths["root"])
    out = paths["root"] / "build" / "pinmux.json"
    if out.exists():
        out.unlink()

    specs = []
    if getattr(args, "file", None):
        specs = [Path(args.file)]
    elif repo.pinmux_dir.exists() and any(repo.pinmux_dir.glob("*.xlsx")):
        specs = sorted(repo.pinmux_dir.glob("*.xlsx"))
    elif (paths["root"] / "pinmux.xlsx").exists():
        specs = [paths["root"] / "pinmux.xlsx"]
    if not specs:
        print("[pinmux] no input")
        return 0

    try:
        models = [read_pinmux(str(s)) for s in specs]
        pinmux = models[0] if len(models) == 1 else merge_pinmux(models)
        findings = validate_pinmux(pinmux)

        errors = [f for f in findings if f["level"] == "error"]
        for f in findings:
            print(f"  [{f['level']}] {f['code']}: {f['msg']}")

        if errors:
            print(f"[pinmux] {len(specs)} spec(s), {len(findings)} finding(s), {len(errors)} error(s)")
            return 1

        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(pinmux.model_dump_json(indent=2), encoding="utf-8")
        print(f"[pinmux] {len(specs)} spec(s), pads={len(pinmux.pads)} -> {out}")
        return 0
    except Exception as exc:
        print(f"[pinmux] error: {exc}")
        return 1


def cmd_topcsr(args):
    paths = _paths(args.project)
    repo = load_repo(paths["root"])
    out = paths["root"] / "build" / "topcsr.json"
    if out.exists():
        out.unlink()

    soc_path = paths["soc"]
    if not soc_path.exists():
        print("[topcsr] error: build/soc.json not found (run assemble first)")
        return 1
    soc = SoC.model_validate_json(soc_path.read_text(encoding="utf-8"))
    module = f"{soc.top}_top_regs"
    specs = []
    if getattr(args, "file", None):
        specs = [Path(args.file)]
    elif repo.csr_dir.exists() and any(repo.csr_dir.glob("*.xlsx")):
        specs = sorted(repo.csr_dir.glob("*.xlsx"))
    elif (paths["root"] / "top_csr.xlsx").exists():
        specs = [paths["root"] / "top_csr.xlsx"]
    if not specs:
        print("[topcsr] no input")
        return 0

    try:
        models = [read_topcsr(str(s), module=module) for s in specs]
        topcsr = models[0] if len(models) == 1 else merge_topcsr(models, module=module)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(topcsr.model_dump_json(indent=2), encoding="utf-8")
        print(f"[topcsr] {len(specs)} spec(s), regs={len(topcsr.memory_map.registers)} bindings={len(topcsr.bindings)} -> {out}")
        return 0
    except Exception as exc:
        print(f"[topcsr] error: {exc}")
        return 1


def cmd_crg(args):
    paths = _paths(args.project)
    modules = process_crg(paths["root"], gen_tb=getattr(args, "tb", False))
    for m in modules:
        print(f"[crg] {m['module']} <- {m['spec']}")
    print(f"[crg] {len(modules)} module(s) -> {paths['root'] / 'generated' / 'crg'}")
    return 0


def cmd_filelist(args):
    paths = _paths(args.project)
    repo = load_repo(paths["root"])
    top = None
    if paths["soc"].exists():
        top = SoC.model_validate_json(paths["soc"].read_text(encoding="utf-8")).top
    elif repo.soc:
        top = (repo.soc.get("design", {}) or {}).get("name")
    result = generate_filelists(repo, top_name=top)
    print(f"[filelist] {len(result['files'])} file(s) -> {result['outdir']}")
    return 0


def cmd_status(args):
    root = Path(args.project).resolve()
    ws_root = find_workspace(root)
    if ws_root is not None:
        ws = load_workspace(ws_root)
        repo = current_repo(ws, root)
        print(f"workspace : {ws.name} ({ws_root})")
        print(f"default_top: {ws.default_top}")
        print(f"repos     : {len(ws.repos)}")
        if repo is not None:
            print(f"current   : {repo.name}")
    else:
        repo = load_repo(root)
        print(f"repo      : {repo.name} ({root})")
        print("workspace : (no workspace.yaml, single-repo mode)")
    return 0


def cmd_repos(args):
    ws_root = find_workspace(Path(args.project).resolve())
    if ws_root is None:
        print("no workspace.yaml")
        return 0
    ws = load_workspace(ws_root)
    for name, repo in ws.repos.items():
        print(f"{name}\t{repo.vlnv or ''}")
    return 0


def cmd_tops(args):
    root = Path(args.project).resolve()
    ws_root = find_workspace(root)
    if ws_root is not None:
        ws = load_workspace(ws_root)
        if ws.default_top:
            print(ws.default_top)
        for repo in ws.repos.values():
            design = (repo.soc or {}).get("design", {}) or {}
            if design.get("name"):
                print(design["name"])
    else:
        repo = load_repo(root)
        design = (repo.soc or {}).get("design", {}) or {}
        if design.get("name"):
            print(design["name"])
    return 0


def cmd_clean(args):
    paths = _paths(args.project)
    build = paths["root"] / "build"
    if build.exists():
        shutil.rmtree(build)
        print("[clean] removed build/")
    return 0


def cmd_create(args):
    messages = create_project(args.prj, sub=args.sub, init=args.init, no_git=args.no_git)
    for message in messages:
        print(f"[create] {message}")
    return 0


def cmd_hier(args):
    return cmd_generate(argparse.Namespace(**{**vars(args), "gen": "top"}))


def cmd_release(args):
    paths = _paths(args.project)
    repo = load_repo(paths["root"])
    from ..release import release
    out = release(repo, args.version)
    print(f"[release] -> {out}")
    return 0


def cmd_deps(args):
    root = Path(args.project).resolve()
    ws_root = find_workspace(root)
    if ws_root is None:
        print("no workspace.yaml")
        return 0
    ws = load_workspace(ws_root)
    from ..deps import check
    findings = check(ws)
    for f in findings:
        print(f"[deps] {f['level']} {f['code']}: {f['msg']}")
    print(f"[deps] {len(findings)} issue(s)")
    return 1 if any(f["level"] == "error" for f in findings) else 0


def build_parser():
    parser = argparse.ArgumentParser(prog="soc-itg")
    parser.add_argument("-C", "--project", default=".", help="project directory")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("parse")
    sub.add_parser("assemble")
    sub.add_parser("check")
    sub.add_parser("connect")

    gen = sub.add_parser("generate")
    gen.add_argument("-g", "--gen", default="all", choices=["all", "top", "csr", "pinmux", "sdc", "ral", "docs", "verify"])

    build = sub.add_parser("build")
    build.add_argument("-g", "--gen", default="all", choices=["all", "top", "csr", "pinmux", "sdc", "ral", "docs", "verify"])
    build.add_argument("--fail-on-error", action="store_true")

    pinmux = sub.add_parser("pinmux")
    pinmux.add_argument("file", nargs="?")

    topcsr = sub.add_parser("topcsr")
    topcsr.add_argument("file", nargs="?")

    crg = sub.add_parser("crg")
    crg.add_argument("--tb", action="store_true")

    sub.add_parser("status")
    sub.add_parser("repos")
    sub.add_parser("tops")
    sub.add_parser("filelist")
    sub.add_parser("clean")

    create = sub.add_parser("create")
    create.add_argument("--prj", required=True)
    create.add_argument("--sub")
    create.add_argument("--init", action="store_true")
    create.add_argument("--no-git", action="store_true")

    itg = sub.add_parser("itg")
    itg.add_argument("--top")

    ipgen = sub.add_parser("ipgen")
    ipgen.add_argument("--top")
    ipgen.add_argument("--regs")
    ipgen.add_argument("--vlnv")

    flow = sub.add_parser("flow")
    flow.add_argument("tool")
    flow.add_argument("--top")

    verdi = sub.add_parser("verdi")
    verdi.add_argument("--top", nargs="*")
    verdi.add_argument("--no-run", action="store_true", help="只生成 filelist,不启动 Verdi GUI")
    verdi.add_argument("--com", action="store_true", help="先做 Verdi 批处理编译(导入/elaborate),再打开 GUI")

    vcs = sub.add_parser("vcs")
    vcs.add_argument("--top", nargs="*")
    vcs.add_argument("--no-run", action="store_true", help="只生成 filelist,不执行 VCS 编译")

    dc = sub.add_parser("dc")
    dc.add_argument("--top", nargs="*")

    setp = sub.add_parser("set")
    setp.add_argument("key")
    setp.add_argument("value")

    sub.add_parser("hier")

    release = sub.add_parser("release")
    release.add_argument("--version", required=True)

    sub.add_parser("deps")

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    handlers = {
        "parse": cmd_parse,
        "assemble": cmd_assemble,
        "check": cmd_check,
        "connect": cmd_connect,
        "generate": cmd_generate,
        "build": cmd_build,
        "pinmux": cmd_pinmux,
        "topcsr": cmd_topcsr,
        "crg": cmd_crg,
        "status": cmd_status,
        "repos": cmd_repos,
        "tops": cmd_tops,
        "filelist": cmd_filelist,
        "clean": cmd_clean,
        "create": cmd_create,
        "itg": cmd_itg,
        "ipgen": cmd_ipgen,
        "flow": cmd_flow,
        "verdi": cmd_open,
        "vcs": cmd_open,
        "dc": cmd_open,
        "set": cmd_set,
        "hier": cmd_hier,
        "release": cmd_release,
        "deps": cmd_deps,
    }
    if args.command is None:
        parser.print_help()
        return 0
    return handlers[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
