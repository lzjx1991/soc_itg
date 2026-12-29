import sys
import unittest
import tempfile
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from soc_itg.model.soc import SoC, Instance
from soc_itg.model.ir import Component, Port
from soc_itg.clock_bindings import with_clock_loads

class ClockBindingsTest(unittest.TestCase):
    def test_real_csv_parsing(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            crg_dir = base / "crg"
            crg_dir.mkdir()
            spec_dir = crg_dir / "my_crg"
            spec_dir.mkdir()
            with open(spec_dir / "top_cfg.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["KEY", "VALUE"])
                w.writerow(["MODULE", "my_crg"])
                w.writerow(["VERSION", "1.0.0"])
            with open(spec_dir / "ports.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["NAME", "KIND", "FREQ_MHZ"])
                w.writerow(["ref_clk", "clk", "24"])
            with open(spec_dir / "clock_plan.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["NAME", "TYPE", "PARENT", "LOADS"])
                w.writerow(["bus_clk", "passthrough", "ref_clk", "u_peri.pclk"])
            with open(spec_dir / "reset_plan.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["NAME", "TYPE"])
                w.writerow(["rstn", "sync"])

            comp_crg = Component(vlnv="itg:ip:my_crg:1.0", ports=[Port(name="bus_clk", direction="out")])
            comp_peri = Component(vlnv="itg:ip:peri:1.0", ports=[Port(name="pclk", direction="in")])
            soc = SoC(
                instances=[
                    Instance(name="u_crg", vlnv="itg:ip:my_crg:1.0"),
                    Instance(name="u_peri", vlnv="itg:ip:peri:1.0"),
                ],
                components={"itg:ip:my_crg:1.0": comp_crg, "itg:ip:peri:1.0": comp_peri}
            )
            new_soc = with_clock_loads(base, soc)
            self.assertNotEqual(id(soc), id(new_soc))
            found = False
            for conn in new_soc.connections:
                if conn.driver == "u_crg.bus_clk":
                    self.assertIn("u_peri.pclk", conn.loads)
                    self.assertIn("my_crg", conn.origin)
                    self.assertIn("clock_plan row 2", conn.origin)
                    found = True
            self.assertTrue(found)

    def test_ambiguity_with_disambiguation(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            crg_dir = base / "crg"
            crg_dir.mkdir()
            spec_dir = crg_dir / "my_crg"
            spec_dir.mkdir()
            with open(spec_dir / "top_cfg.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["KEY", "VALUE"])
                w.writerow(["MODULE", "my_crg"])
                w.writerow(["VERSION", "1.0.0"])
                w.writerow(["CRG_INSTANCE", "u_crg1"])
            with open(spec_dir / "ports.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["NAME", "KIND", "FREQ_MHZ"])
                w.writerow(["ref_clk", "clk", "24"])
            with open(spec_dir / "clock_plan.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["NAME", "TYPE", "PARENT", "LOADS"])
                w.writerow(["bus_clk", "passthrough", "ref_clk", "u_peri.pclk"])
            with open(spec_dir / "reset_plan.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["NAME", "TYPE"])
                w.writerow(["rstn", "sync"])

            comp_crg = Component(vlnv="itg:ip:my_crg:1.0", ports=[Port(name="bus_clk", direction="out")])
            comp_peri = Component(vlnv="itg:ip:peri:1.0", ports=[Port(name="pclk", direction="in")])
            soc = SoC(
                instances=[
                    Instance(name="u_crg0", vlnv="itg:ip:my_crg:1.0"),
                    Instance(name="u_crg1", vlnv="itg:ip:my_crg:1.0"),
                    Instance(name="u_peri", vlnv="itg:ip:peri:1.0"),
                ],
                components={"itg:ip:my_crg:1.0": comp_crg, "itg:ip:peri:1.0": comp_peri}
            )
            new_soc = with_clock_loads(base, soc)
            found = False
            for conn in new_soc.connections:
                if conn.driver == "u_crg1.bus_clk":
                    found = True
            self.assertTrue(found)

    def test_no_matching_crg_error(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            crg_dir = base / "crg"
            crg_dir.mkdir()
            spec_dir = crg_dir / "my_crg"
            spec_dir.mkdir()
            with open(spec_dir / "top_cfg.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["KEY", "VALUE"])
                w.writerow(["MODULE", "my_crg"])
                w.writerow(["VERSION", "1.0.0"])
            with open(spec_dir / "ports.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["NAME", "KIND", "FREQ_MHZ"])
                w.writerow(["ref_clk", "clk", "24"])
            with open(spec_dir / "clock_plan.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["NAME", "TYPE", "PARENT", "LOADS"])
                w.writerow(["bus_clk", "passthrough", "ref_clk", "u_peri.pclk"])
            with open(spec_dir / "reset_plan.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["NAME", "TYPE"])
                w.writerow(["rstn", "sync"])

            comp_peri = Component(vlnv="itg:ip:peri:1.0", ports=[Port(name="pclk", direction="in")])
            soc = SoC(
                instances=[Instance(name="u_peri", vlnv="itg:ip:peri:1.0")],
                components={"itg:ip:peri:1.0": comp_peri}
            )
            with self.assertRaises(ValueError) as cm:
                with_clock_loads(base, soc)
            self.assertIn("No matching CRG instance", str(cm.exception))

if __name__ == "__main__":
    unittest.main()
