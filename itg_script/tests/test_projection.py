import unittest
from soc_itg.model.netlist import Netlist, InstanceSpec, PortSpec, Net, Endpoint, TieBinding, Assign
from soc_itg.project_hierarchy import project
from soc_itg.generators.netlist_emit import emit_netlist

class TestProjection(unittest.TestCase):
    def test_basic_projection(self):
        nl = Netlist(
            top="top",
            ports=[PortSpec(name="clk", direction="input")],
            instances=[
                InstanceSpec(name="peri.timer", module="timer", ports=[
                    PortSpec(name="clk", direction="input"),
                    PortSpec(name="irq", direction="output")
                ]),
                InstanceSpec(name="cpu", module="cpu_core", ports=[
                    PortSpec(name="clk", direction="input"),
                    PortSpec(name="irq", direction="input")
                ])
            ],
            nets=[
                Net(name="clk", endpoints=[
                    Endpoint(instance="", port="clk", direction="input"),
                    Endpoint(instance="peri.timer", port="clk", direction="input"),
                    Endpoint(instance="cpu", port="clk", direction="input")
                ]),
                Net(name="irq_net", endpoints=[
                    Endpoint(instance="peri.timer", port="irq", direction="output"),
                    Endpoint(instance="cpu", port="irq", direction="input")
                ])
            ]
        )

        projected = project(nl)
        self.assertIn("top", projected)
        self.assertIn("peri_wrapper", projected)

        top_nl = projected["top"]
        inst_names = {i.name for i in top_nl.instances}
        self.assertIn("peri", inst_names)
        self.assertIn("cpu", inst_names)

        peri_nl = projected["peri_wrapper"]
        self.assertEqual(len(peri_nl.instances), 1)
        self.assertEqual(peri_nl.instances[0].name, "timer")

        for name, sub_nl in projected.items():
            verilog = emit_netlist(sub_nl)
            self.assertTrue(verilog.startswith(f"module {name}"))

    def test_ties_and_assigns(self):
        nl = Netlist(
            top="top",
            instances=[
                InstanceSpec(name="sub.inst", module="leaf", ports=[
                    PortSpec(name="in", direction="input"),
                    PortSpec(name="out", direction="output")
                ])
            ],
            nets=[
                Net(name="w", endpoints=[
                    Endpoint(instance="sub.inst", port="out", direction="output")
                ])
            ],
            ties=[
                TieBinding(instance="sub.inst", port="in", value=1)
            ],
            assigns=[
                Assign(target="o", expr="w")
            ]
        )
        nl.ports.append(PortSpec(name="o", direction="output"))

        projected = project(nl)
        self.assertIn("sub_wrapper", projected)
        sub_nl = projected["sub_wrapper"]
        self.assertEqual(len(sub_nl.ties), 1)
        self.assertEqual(sub_nl.ties[0].instance, "inst")

        top_nl = projected["top"]
        self.assertEqual(len(top_nl.assigns), 1)

    def test_nested_source(self):
        nl = Netlist(
            top="top",
            instances=[
                InstanceSpec(name="a.b.c", module="leaf", ports=[
                    PortSpec(name="out", direction="output")
                ]),
                InstanceSpec(name="d", module="sink", ports=[
                    PortSpec(name="in", direction="input")
                ])
            ],
            nets=[
                Net(name="n", endpoints=[
                    Endpoint(instance="a.b.c", port="out", direction="out"),
                    Endpoint(instance="d", port="in", direction="in")
                ])
            ]
        )
        projected = project(nl)
        self.assertIn("a_wrapper", projected)
        self.assertIn("a_b_wrapper", projected)

        a_nl = projected["a_wrapper"]
        a_port = next(p for p in a_nl.ports if p.name == "n")
        self.assertEqual(a_port.direction, "output")

        ab_nl = projected["a_b_wrapper"]
        ab_port = next(p for p in ab_nl.ports if p.name == "n")
        self.assertEqual(ab_port.direction, "output")

    def test_flat_no_change(self):
        nl = Netlist(
            top="top",
            instances=[InstanceSpec(name="u0", module="m")],
            nets=[Net(name="n", endpoints=[Endpoint(instance="u0", port="p")])]
        )
        projected = project(nl)
        self.assertEqual(len(projected), 1)
        self.assertIn("top", projected)
        self.assertEqual(projected["top"], nl)

if __name__ == "__main__":
    unittest.main()
