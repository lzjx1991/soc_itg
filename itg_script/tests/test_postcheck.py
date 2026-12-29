import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from soc_itg.checkers.netlist import check_netlist
from soc_itg.model.netlist import Assign, Endpoint, InstanceSpec, Net, Netlist, PortSpec, TieBinding


def port(name, direction, width=1):
    return PortSpec(name=name, direction=direction, width=width)


def instance(name, *ports):
    return InstanceSpec(name=name, module='block', ports=list(ports))


def errors(nl):
    return [f['code'] for f in check_netlist(nl) if f['level'] == 'error']


class PostcheckTest(unittest.TestCase):
    def test_direct_fanout_and_distinct_drivers(self):
        nl = Netlist(instances=[instance('u', port('q', 'out'), port('r', 'out'),
                                         port('a', 'in'), port('b', 'in'))],
                     nets=[Net(name='u_q', endpoints=[Endpoint(instance='u', port='q'),
                               Endpoint(instance='u', port=p)]) for p in ('a', 'b')])
        self.assertEqual(check_netlist(nl), [])
        nl.nets[1].endpoints[0].port = 'r'
        self.assertEqual(errors(nl), ['MULTIPLE_DRIVERS'])

    def test_top_directions_and_fanout(self):
        nl = Netlist(
            ports=[port('clk', 'input'), port('done', 'out')],
            instances=[instance('u', port('a', 'in'), port('b', 'input'), port('q', 'output'))],
            nets=[Net(name='clk', endpoints=[Endpoint(port='clk', direction='in'),
                    Endpoint(instance='u', port='a', direction='input'), Endpoint(instance='u', port='b')]),
                  Net(name='done', endpoints=[Endpoint(port='done', direction='output'),
                    Endpoint(instance='u', port='q', direction='out')])])
        self.assertEqual(check_netlist(nl), [])
        nl.assigns.append(Assign(target='clk', expr="1'b1"))
        self.assertEqual(errors(nl), ['MULTIPLE_DRIVERS'])

    def test_omitted_and_floating_inputs(self):
        nl = Netlist(instances=[instance('u', port('a', 'in'), port('b', 'input'), port('q', 'out'))],
                     nets=[Net(name='n', endpoints=[Endpoint(instance='u', port='b')])])
        findings = check_netlist(nl)
        self.assertCountEqual(errors(nl), ['UNCONNECTED_INPUT', 'UNDRIVEN_INPUT'])
        self.assertTrue(any('u.a' in f['msg'] for f in findings))
        self.assertTrue(any('u.b' in f['msg'] for f in findings))

    def test_tie_conflicts(self):
        tie = TieBinding(instance='u', port='a', value=1)
        nl = Netlist(instances=[instance('u', port('a', 'input'))], ties=[tie])
        self.assertEqual(check_netlist(nl), [])
        nl.ties.append(tie)
        self.assertEqual(errors(nl), ['MULTIPLE_DRIVERS'])
        nl.ties.pop()
        nl.nets.append(Net(name='n', endpoints=[Endpoint(instance='u', port='a')]))
        nl.assigns.append(Assign(target='n', expr="1'b0"))
        self.assertEqual(errors(nl), ['MULTIPLE_DRIVERS'])

    def test_assign_ranges_and_order(self):
        nl = Netlist(ports=[port('src', 'input', 4), port('dst', 'output', 8)],
                     nets=[Net(name='bus', width=8)], assigns=[
                         Assign(target='dst', expr='bus'),
                         Assign(target='bus[3:0]', expr="{src[2:1], {src[0], 1'b1}}"),
                         Assign(target='bus[7:4]', expr="4'hF")])
        self.assertEqual(check_netlist(nl), [])
        nl.assigns[-1] = Assign(target='bus[6:3]', expr='src')
        self.assertCountEqual(errors(nl), ['MULTIPLE_DRIVERS', 'UNDRIVEN_INPUT'])

    def test_bad_assignments(self):
        nl = Netlist(nets=[Net(name='n', width=2), Net(name='floating')])
        for expr, code in [('missing', 'UNKNOWN_NET'), ('n[2]', 'INVALID_SLICE'),
                           ("3'd0", 'WIDTH_MISMATCH'), ("{floating, 1'b0}", 'UNDRIVEN_INPUT')]:
            with self.subTest(expr=expr):
                nl.assigns = [Assign(target='n', expr=expr)]
                self.assertEqual(errors(nl), [code])

    def test_port_checks(self):
        nl = Netlist(top='3bad', instances=[instance('u', port('q', 'output', 2))],
                     nets=[Net(name='n', endpoints=[Endpoint(instance='u', port='q', direction='in'),
                           Endpoint(instance='absent', port='q')])],
                     ties=[TieBinding(instance='u', port='missing')])
        self.assertCountEqual(errors(nl), ['INVALID_IDENTIFIER', 'DIRECTION_MISMATCH',
                                           'WIDTH_MISMATCH', 'UNKNOWN_INSTANCE', 'UNKNOWN_PORT'])

    def test_generated_blocks_and_pad(self):
        nl = Netlist(ports=[port('PAD_A', 'inout')], instances=[
            instance('u_pinmux', port('pad_a', 'inout'), port('ip_u_q', 'input'), port('pclk', 'input')),
            instance('u_top_regs', port('i_status_q', 'input'), port('pclk', 'input'))],
            nets=[Net(name='PAD_A', tri_state=True, endpoints=[Endpoint(port='PAD_A'),
                  Endpoint(instance='u_pinmux', port='pad_a')])])
        self.assertEqual(errors(nl), ['UNCONNECTED_INPUT'] * 2)
        self.assertEqual([f['level'] for f in check_netlist(nl) if 'pclk' in f['msg']], ['warning'] * 2)
        nl.nets.append(Net(name='q', endpoints=[Endpoint(instance='u_pinmux', port='ip_u_q'),
                       Endpoint(instance='u_top_regs', port='i_status_q', direction='in')]))
        nl.assigns.append(Assign(target='q', expr='PAD_A'))
        self.assertEqual(errors(nl), [])
