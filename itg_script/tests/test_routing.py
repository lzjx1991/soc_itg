import unittest

from soc_itg.model import Component, Connection, Instance, Port, SoC
from soc_itg.model.netlist import Netlist
from soc_itg.routing import lower_connections


def route(*pairs):
    cell = Component(vlnv='v:l:cell:1', ports=[
        Port(name=pin, direction=direction, width=width)
        for pin, direction, width in [('o', 'out', 1), ('i', 'in', 1), ('bus', 'out', 4),
                                      ('pair', 'in', 2), ('word', 'in', 4)]
    ])
    soc = SoC(components={cell.vlnv: cell}, instances=[
        Instance(name=n, vlnv=cell.vlnv) for n in ('a', 'b', 'c', 'd', 'sub.a', 'sub_a')
    ])
    connections = [p if isinstance(p, Connection) else Connection(a=p[0], b=p[1], origin='row 2')
                   for p in pairs]
    nl = Netlist()
    lower_connections(soc, connections, nl)
    return nl


class RoutingTest(unittest.TestCase):
    def test_concat_and_reuse(self):
        nl = route(('c.word', "{a.o, b.o, 2'b00}"), (['a.o', 'b.o'], 'd.pair'), ('a.o', 'b.i'))
        self.assertEqual({a.target: a.expr for a in nl.assigns},
                         {'c_word': "{a_o, b_o, 2'b00}", 'd_pair': '{b_o, a_o}'})
        self.assertEqual(len(nl.nets), 4)

    def test_split(self):
        for loads in ('{a.i, b.pair, c.i}', ['c.i', 'b.pair', 'a.i']):
            nl = route((loads, 'd.bus'))
            self.assertEqual({a.target: a.expr for a in nl.assigns},
                             {'a_i': 'd_bus[3]', 'b_pair': 'd_bus[2:1]', 'c_i': 'd_bus[0]'})

    def test_merge_broadcast(self):
        nl = route(('a.i', 'a.o'), ('a.o', '{b.i,c.i}'), Connection(driver='a.o', loads=['d.i']))
        self.assertEqual(len(nl.nets), 1)
        self.assertEqual(len(nl.nets[0].endpoints), 5)

    def test_constants_and_open(self):
        nl = route(("4'hC", 'a.word'), ('b.i', '1'), ('none', 'c.o'))
        self.assertEqual(nl.assigns[0].expr, "4'hC")
        self.assertEqual(nl.ties[0].value, 1)
        self.assertEqual(len(nl.nets), 1)

    def test_dotted_leaf_and_name_collision(self):
        nl = route(('sub.a.o', 'a.i'), ('sub_a.o', 'b.i'))
        self.assertEqual(nl.nets[0].endpoints[0].instance, 'sub.a')
        self.assertEqual(len({n.name for n in nl.nets}), 2)
        for n in nl.nets:
            self.assertRegex(n.name, r'^[a-z_][a-z0-9_]*$')

    def test_duplicate_yaml_direct_and_excel_fanout(self):
        direct = Connection(a='b.i', b='a.o', origin='soc.yaml:3')
        fanout = Connection(driver='a.o', loads=['b.i', 'c.i'], origin='routes.xlsx:7')
        for records in ((direct, fanout), (fanout, direct), (direct, direct, fanout, fanout)):
            with self.subTest(records=records):
                nl = route(*records)
                self.assertEqual(len(nl.nets), 1)
                self.assertEqual(sorted((e.instance, e.port) for e in nl.nets[0].endpoints),
                                 [('a', 'o'), ('b', 'i'), ('c', 'i')])
        with self.assertRaisesRegex(ValueError, 'routes.xlsx:7.*c.i'):
            route(direct, ('d.o', 'c.i'), fanout)

    def test_open_input_reported_by_postchecker(self):
        from soc_itg.checkers.netlist import check_netlist
        from soc_itg.connectivity import build_netlist

        cpu = Component(vlnv='v:l:cpu:1', ports=[Port(name='dbg', direction='in')])
        for a, b in [('cpu0.dbg', 'none'), ('none', 'cpu0.dbg')]:
            with self.subTest(a=a, b=b):
                soc = SoC(components={cpu.vlnv: cpu}, instances=[Instance(name='cpu0', vlnv=cpu.vlnv)],
                          connections=[Connection(a=a, b=b)])
                findings = check_netlist(build_netlist(soc))
                self.assertEqual([(f['level'], f['code']) for f in findings], [('error', 'UNCONNECTED_INPUT')])
                self.assertIn('cpu0.dbg', findings[0]['msg'])

    def test_invalid(self):
        for pair in [('a.o', 'b.o'), ('a.i', 'b.i'), ('a.o', 'c.word'), ('a.bus', '{b.i,c.i}'),
                     ('a.o', 'x.i'), ('a.bad', 'b.i'), ('a.i', "1'b2"), ('a.i', "2'b00"),
                     ('{a.o,b.i}', 'c.pair'), ('{a.o,}', 'c.i'), ('a.o', '{b.i,b.i}'),
                     ('a.o', '1'), ('a.i', []), ('none', 'none')]:
            with self.subTest(pair=pair), self.assertRaisesRegex(ValueError, 'row 2'):
                route(pair)
        for first in ('a.o', 'none', '1'):
            with self.subTest(first=first), self.assertRaises(ValueError):
                route((first, 'c.i'), ('b.o', 'c.i'))
        with self.assertRaises(ValueError):
            route(Connection(driver='a.bus', loads=['b.pair', 'c.pair']))
