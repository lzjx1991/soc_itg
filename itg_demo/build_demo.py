import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "itg_script" / "src"))
from soc_itg.model import Port, BusInterface, FileSet, FileItem, Component
from soc_itg.ipxact.writer import write_component_file

VLOG = {"in": "input", "out": "output", "inout": "inout"}

PAD_CELLS = """`timescale 1ns/1ps

module pad_wrapper #(parameter CFG_W = 8) (
  inout  wire pad,
  input  wire data_i,
  output wire data_o,
  input  wire oe,
  input  wire ie,
  input  wire [CFG_W-1:0] cfg
);
  assign pad = oe ? data_i : 1'bz;
  assign data_o = ie ? pad : 1'b0;
endmodule

module ana_pad_wrapper (
  inout wire pad
);
endmodule
"""

BUS = {
    "AXI": {"clk": "ACLK", "rst": "ARESETn",
            "m": [("AWADDR", 32), ("AWLEN", 8), ("AWSIZE", 3), ("AWBURST", 2), ("AWVALID", 1),
                  ("WDATA", 64), ("WSTRB", 8), ("WLAST", 1), ("WVALID", 1), ("ARADDR", 32),
                  ("ARLEN", 8), ("ARSIZE", 3), ("ARBURST", 2), ("ARVALID", 1), ("BREADY", 1), ("RREADY", 1)],
            "s": [("AWREADY", 1), ("WREADY", 1), ("BRESP", 2), ("BVALID", 1), ("ARREADY", 1),
                  ("RDATA", 64), ("RRESP", 2), ("RLAST", 1), ("RVALID", 1)]},
    "AHB": {"clk": "HCLK", "rst": "HRESETn",
            "m": [("HADDR", 32), ("HTRANS", 2), ("HWRITE", 1), ("HSIZE", 3), ("HBURST", 3),
                  ("HWDATA", 32), ("HSEL", 1)],
            "s": [("HRDATA", 32), ("HREADY", 1), ("HRESP", 1)]},
    "APB": {"clk": "PCLK", "rst": "PRESETn",
            "m": [("PADDR", 32), ("PSELx", 1), ("PENABLE", 1), ("PWRITE", 1), ("PWDATA", 32)],
            "s": [("PRDATA", 32), ("PREADY", 1), ("PSLVERR", 1)]},
    "AXIS": {"clk": "ACLK", "rst": "ARESETn",
             "m": [("TDATA", 64), ("TVALID", 1), ("TLAST", 1), ("TKEEP", 8), ("TSTRB", 8)],
             "s": [("TREADY", 1)]},
}


def _rtl(module, ports):
    decls = []
    for p in ports:
        rng = f"[{p.width - 1}:0] " if p.width > 1 else ""
        decls.append(f"  {VLOG[p.direction]} {rng}{p.name}")
    return f"module {module} (\n" + ",\n".join(decls) + "\n);\nendmodule\n"


def build_ip(repo_name, lib, name, interfaces, extra=()):
    vlnv = f"itg.demo:{lib}:{name}:1.0.0"
    repo = ROOT / repo_name
    (repo / "rtl").mkdir(parents=True, exist_ok=True)
    (repo / "ipxact").mkdir(parents=True, exist_ok=True)
    ports, bis = [], []
    for iface, mode, busname in interfaces:
        spec = BUS[busname]
        port_maps = {}
        for logical, width in spec["m"] + spec["s"]:
            direction = "out" if (mode == "master" and (logical, width) in spec["m"]) or \
                                 (mode == "slave" and (logical, width) in spec["s"]) else "in"
            phys = f"{iface}_{logical.lower()}"
            ports.append(Port(name=phys, direction=direction, width=width))
            port_maps[logical] = phys
        ports.append(Port(name=f"{iface}_{spec['clk'].lower()}", direction="in", width=1))
        ports.append(Port(name=f"{iface}_{spec['rst'].lower()}", direction="in", width=1))
        bis.append(BusInterface(name=iface, mode=mode, bus_type=busname, port_maps=port_maps))
    for pn, pd, pw in extra:
        ports.append(Port(name=pn, direction=pd, width=pw))
    comp = Component(vlnv=vlnv, ports=ports, bus_interfaces=bis,
                     file_sets=[FileSet(name="rtl", files=[FileItem(name=f"rtl/{name}.v", file_type="verilogSource")])])
    (repo / f"{repo_name}_info.yaml").write_text(f"name: {repo_name}\nvlnv: {vlnv}\n", encoding="utf-8")
    write_component_file(comp, repo / "ipxact" / f"{name}.xml")
    (repo / "rtl" / f"{name}.v").write_text(_rtl(name, ports), encoding="utf-8")
    return vlnv


def build_crg_component():
    vlnv = "itg.demo:crg:crg_top:1.0.0"
    repo = ROOT / "repo_crg"
    (repo / "ipxact").mkdir(parents=True, exist_ok=True)
    ports = [Port(name="clk", direction="in", width=1), Port(name="rst_n", direction="in", width=1),
             Port(name="pclk", direction="in", width=1), Port(name="preset_n", direction="in", width=1),
             Port(name="psel", direction="in", width=1), Port(name="penable", direction="in", width=1),
             Port(name="pwrite", direction="in", width=1), Port(name="paddr", direction="in", width=12),
             Port(name="pwdata", direction="in", width=32), Port(name="prdata", direction="out", width=32),
             Port(name="pready", direction="out", width=1), Port(name="clk_core", direction="out", width=1),
             Port(name="rst_sync", direction="out", width=1)]
    comp = Component(vlnv=vlnv, ports=ports)
    (repo / "repo_crg_info.yaml").write_text(f"name: repo_crg\nvlnv: {vlnv}\n", encoding="utf-8")
    write_component_file(comp, repo / "ipxact" / "crg_top.xml")
    return vlnv


def write_pinmux():
    repo = ROOT / "repo_top" / "pinmux"
    repo.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    pads = wb.active
    pads.title = "pads"
    pads.append(["pad", "type", "wrapper", "security", "DS[3]", "PULL[2]"])
    pads.append(["PAD_GPIO0", "digital", "IO_BIDIR", "nonsecure", "0b010", "0b01"])
    pads.append(["PAD_GPIO1", "digital", "IO_BIDIR", "nonsecure", "0b010", "0b01"])
    pads.append(["PAD_UART0", "digital", "IO_BIDIR", "secure", "0b011", "0b10"])
    pads.append(["PAD_VDDA", "analog", "ANA_BUF", "nonsecure", None, None])
    fs = wb.create_sheet("function_share")
    fs.append(["group", "pad", "function0", "function1"])
    fs.append(["A", "PAD_GPIO0", "gpio0.gpio_out", "uart0.uart_tx"])
    fs.append(["A", "PAD_GPIO1", "gpio0.gpio_in", "uart0.uart_rx"])
    ps = wb.create_sheet("padshare")
    ps.append(["pad", "pin0", "pin1"])
    ps.append(["PAD_UART0", "uart0.uart_tx", "uart0.uart_rx"])
    bs = wb.create_sheet("bist_share")
    bs.append(["pad", "bist_func0"])
    bs.append(["PAD_GPIO0", "gpio0.gpio_out"])
    bs.append(["PAD_GPIO1", "gpio0.gpio_in"])
    bs.append(["PAD_UART0", "uart0.uart_tx"])
    bs.append(["BIST_ENTRY"])
    bs.append(["bist_mode", "pad", "value"])
    bs.append([0, "PAD_UART0", 1])
    wb.save(repo / "pinmux.xlsx")


def write_crg():
    repo = ROOT / "repo_top" / "crg"
    repo.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    cfg = wb.active
    cfg.title = "top_cfg"
    cfg.append(["KEY", "VALUE"])
    cfg.append(["MODULE", "crg"])
    cfg.append(["VERSION", "1.0"])
    ports = wb.create_sheet("ports")
    ports.append(["NAME", "KIND", "FREQ_MHZ", "DESC"])
    ports.append(["clk", "clk", 100, "ref clock"])
    ports.append(["rst_n", "rst", None, "ext reset"])
    clk = wb.create_sheet("clock_plan")
    clk.append(["NAME", "TYPE", "PARENT", "PARENT2", "RATIO_DEF", "RATIO_MAX", "GATE", "HW_EN", "RST", "EXPORT", "DESC"])
    clk.append(["clk_core", "divider", "clk", None, 2, 8, "是", None, None, None, "core clock"])
    rst = wb.create_sheet("reset_plan")
    rst.append(["NAME", "TYPE", "PARENT", "HW_SRC", "SW", "CLK", "MCP", "EXPORT", "DESC"])
    rst.append(["rst_sync", "sync", "rst_n", None, "是", "clk_core", None, None, "core reset"])
    wb.save(repo / "crg.xlsx")


def write_csr():
    repo = ROOT / "repo_top" / "csr"
    repo.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "registers"
    ws.append(["block", "reg", "offset", "field", "msb", "lsb", "type", "reset", "security", "bind"])
    ws.append(["TOP", "SYS_CTRL", "0x0", "EN", 0, 0, "rw", 0, "nonsecure", "uart0.test_en"])
    ws.append(["TOP", "STATUS", "0x4", "READY", 0, 0, "ro", 0, "nonsecure", "uart0.status_out"])
    ws.append(["TOP", "SCRATCH", "0x8", "VAL", 7, 0, "rw", 0, "nonsecure", None])
    wb.save(repo / "csr.xlsx")


IPS = [
    ("cpu0", "repo_cpu", "cpu", "cpu", [("m_axi", "master", "AXI")],
     [("ctrl_out", "out", 1), ("dbg", "in", 1), ("test_en", "in", 1)]),
    ("axi_ic", "repo_axi_ic", "bus", "axi_ic",
     [("s_axi", "slave", "AXI"), ("m_axi0", "master", "AXI"), ("m_axi1", "master", "AXI"), ("m_axi2", "master", "AXI")], []),
    ("axi2ahb", "repo_axi2ahb", "bus", "axi2ahb", [("s_axi", "slave", "AXI"), ("m_ahb", "master", "AHB")], []),
    ("ahb_sram", "repo_ahb_sram", "mem", "ahb_sram", [("s_ahb", "slave", "AHB")], []),
    ("axi2apb", "repo_axi2apb", "bus", "axi2apb",
     [("s_axi", "slave", "AXI"), ("m_apb0", "master", "APB"), ("m_apb1", "master", "APB")], []),
    ("uart0", "repo_uart", "periph", "uart", [("s_apb", "slave", "APB")],
     [("uart_tx", "out", 1), ("uart_rx", "in", 1), ("ctrl_in", "in", 1), ("test_en", "in", 1), ("status_out", "out", 1)]),
    ("gpio0", "repo_gpio", "periph", "gpio", [("s_apb", "slave", "APB")],
     [("gpio_out", "out", 1), ("gpio_in", "in", 1)]),
    ("dma0", "repo_dma", "periph", "dma", [("s_axi", "slave", "AXI"), ("m_axis", "master", "AXIS")], []),
    ("stream_sink0", "repo_stream_sink", "periph", "stream_sink", [("s_axis", "slave", "AXIS")], []),
    ("glue0", "repo_glue", "glue", "glue", [], [("i", "in", 1), ("o", "out", 1)]),
]


def main():
    vlnvs = {}
    clock_loads = []
    reset_loads = []
    for inst, repo_name, lib, name, interfaces, extra in IPS:
        vlnvs[inst] = build_ip(repo_name, lib, name, interfaces, extra)
        for iface, _, busname in interfaces:
            spec = BUS[busname]
            clock_loads.append(f"{inst}.{iface}_{spec['clk'].lower()}")
            reset_loads.append(f"{inst}.{iface}_{spec['rst'].lower()}")
    vlnvs["crg0"] = build_crg_component()
    (ROOT / "repo_glue" / "rtl" / "glue.v").write_text(
        "module glue (input i, output o);\n  assign o = i & 1'b1;\nendmodule\n", encoding="utf-8")

    top = ROOT / "repo_top"
    top.mkdir(parents=True, exist_ok=True)
    (top / "rtl").mkdir(parents=True, exist_ok=True)
    (top / "rtl" / "pad_cells.v").write_text(PAD_CELLS, encoding="utf-8")
    (top / "repo_top_info.yaml").write_text("name: repo_top\nvlnv: itg.demo:top:itg_demo_top:1.0.0\n", encoding="utf-8")
    dep_repos = []
    for _, r, _, _, _, _ in IPS:
        if r not in dep_repos:
            dep_repos.append(r)
    dep_repos.append("repo_crg")
    lines = ["design:", "  name: itg_demo_top", "  dependence:"]
    for r in dep_repos:
        lines.append(f"    - {r}")
    lines.append("  instances:")
    for inst, _, _, _, _, _ in IPS:
        lines.append(f"    - {{ name: {inst}, vlnv: {vlnvs[inst]}, integrate: false }}")
    lines.append(f"    - {{ name: crg0, vlnv: {vlnvs['crg0']}, integrate: false }}")
    lines.append("  connections:")
    for c in ["cpu0.m_axi = axi_ic.s_axi", "axi_ic.m_axi0 = axi2ahb.s_axi", "axi2ahb.m_ahb = ahb_sram.s_ahb",
              "axi_ic.m_axi1 = axi2apb.s_axi", "axi2apb.m_apb0 = uart0.s_apb", "axi2apb.m_apb1 = gpio0.s_apb",
              "axi_ic.m_axi2 = dma0.s_axi", "dma0.m_axis = stream_sink0.s_axis",
              "glue0.i = cpu0.ctrl_out", "uart0.ctrl_in = glue0.o",
              "cpu0.dbg = none", "cpu0.test_en = 1'b0"]:
        lines.append(f"    - {c}")
    lines.append("    - { driver: crg0.clk_core, loads: [" + ", ".join(clock_loads) + "] }")
    lines.append("    - { driver: crg0.rst_sync, loads: [" + ", ".join(reset_loads) + "] }")
    lines.append("  address_map:")
    lines.append("    - { region: uart0, base: 0x10000000, size: 0x1000 }")
    lines.append("    - { region: gpio0, base: 0x10001000, size: 0x1000 }")
    (top / "soc.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    write_pinmux()
    write_crg()
    write_csr()

    repo_names = [r for _, r, _, _, _, _ in IPS] + ["repo_crg", "repo_top"]
    ws_lines = ["name: itg_demo", "workspace_dir: ${PWD}", "default_top: repo_top", "repos:"]
    for r in repo_names:
        ws_lines.append(f"  - {r}")
    ws_lines.append("eda_dir: ${PWD}/eda_work")
    (ROOT / "workspace.yaml").write_text("\n".join(ws_lines) + "\n", encoding="utf-8")
    (ROOT / ".gitignore").write_text("build/\n.soc_itg/\n", encoding="utf-8")

    from soc_itg.workspace import load_repo
    from soc_itg.generators.filelist import generate_filelists
    for r in repo_names:
        generate_filelists(load_repo(ROOT / r))

    print("demo built at", ROOT)


if __name__ == "__main__":
    main()
