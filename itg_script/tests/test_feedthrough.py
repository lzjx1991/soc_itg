import json
import unittest

from soc_itg.model.soc import SoC, Instance, Connection
from soc_itg.model.ir import Component, Port, BusInterface
from soc_itg.feedthrough import expand_connections, MissingPortError
from soc_itg.connectivity import build_netlist
from soc_itg.checkers.netlist import check_netlist


class TestFeedthrough(unittest.TestCase):
    def setUp(self):
        self.route = Connection(a='a.bus', b='b.bus', origin='wires:4')
        self.soc = SoC(connections=[self.route])
        for name in ('a', 'b', 'x', 'y'):
            key = f'v:l:mod_{name}:1'
            self.soc.instances.append(Instance(name=name, vlnv=key))
            self.soc.components[key] = Component(vlnv=key)
        for name, mode in [('a', 'master'), ('b', 'slave')]:
            comp = self.soc.component_of(name)
            comp.bus_interfaces.append(BusInterface(name='bus', mode=mode, bus_type='APB',
                                                    port_maps={'REQ': 'req', 'ACK': 'ack'}))
            comp.ports = [Port(name='req', direction='out' if name == 'a' else 'in', width=8),
                          Port(name='ack', direction='in' if name == 'a' else 'out')]

    def test_bidirectional_two_hops(self):
        self.route.feedthrough = ['x', 'y']
        for name in self.route.feedthrough:
            self.soc.component_of(name).ports = [
                Port(name=f'{prefix}_ft_a_bus_{signal}', direction=direction, width=width)
                for prefix, direction in [('i', 'in'), ('o', 'out')]
                for signal, width in [('REQ', 8), ('ACK', 1)]
            ]
        wires = expand_connections(self.soc)
        self.assertCountEqual([(c.a, c.b) for c in wires], [
            ('a.req', 'x.i_ft_a_bus_REQ'), ('x.o_ft_a_bus_REQ', 'y.i_ft_a_bus_REQ'),
            ('y.o_ft_a_bus_REQ', 'b.req'), ('b.ack', 'y.i_ft_a_bus_ACK'),
            ('y.o_ft_a_bus_ACK', 'x.i_ft_a_bus_ACK'), ('x.o_ft_a_bus_ACK', 'a.ack')])
        self.assertTrue(all(c.origin == self.route.origin for c in wires))
        self.soc.component_of('y').port('o_ft_a_bus_REQ').width = 1
        with self.assertRaisesRegex(ValueError, 'width 8'):
            expand_connections(self.soc)

    def test_missing_ports(self):
        self.route.feedthrough = ['x']
        with self.assertRaises(MissingPortError) as caught:
            expand_connections(self.soc)
        requests = json.loads(caught.exception.to_json())
        self.assertCountEqual([(r['direction'], r['width']) for r in requests],
                              [('in', 8), ('out', 8), ('in', 1), ('out', 1)])

    def test_incomplete_maps(self):
        bus = self.soc.component_of('b').bus_interfaces[0]
        for mapping in ({}, {'REQ': 'req'}, {'REQ': 'req', 'ACK': 'absent'},
                        {'REQ': 'req', 'ACK': 'req'}, {'REQ': 'req', 'OTHER': 'ack'}):
            with self.subTest(mapping=mapping), self.assertRaisesRegex(ValueError, 'wires:4'):
                bus.port_maps = mapping
                expand_connections(self.soc)

    def test_explicit_route_cannot_be_ignored(self):
        for conn in [Connection(a='a.req', b='b.req', feedthrough=['x']),
                     Connection(driver='a.req', loads=['b.req'], feedthrough=['x']),
                     Connection(a='a.bus', b='b.bus', feedthrough=['x', 'x'])]:
            with self.subTest(conn=conn), self.assertRaises(ValueError):
                self.soc.connections = [conn]
                expand_connections(self.soc)

    def test_only_ordinary_apb_can_use_external_clock_and_reset(self):
        for name in ('a', 'b'):
            comp = self.soc.component_of(name)
            for logical in ('PCLK', 'PRESETN'):
                comp.bus_interfaces[0].port_maps[logical] = logical.lower()
                comp.ports.append(Port(name=logical.lower()))
        errors = check_netlist(build_netlist(self.soc))
        self.assertEqual([f['code'] for f in errors], ['UNCONNECTED_INPUT'] * 4)
        for pin in ('pclk', 'presetn'):
            self.soc.component_of('x').ports.append(Port(name=pin, direction='out'))
            self.soc.connections.append(Connection(driver=f'x.{pin}', loads=[f'a.{pin}', f'b.{pin}']))
        self.assertEqual(check_netlist(build_netlist(self.soc)), [])
        self.route.feedthrough = ['y']
        with self.assertRaisesRegex(ValueError, 'invalid directions'):
            expand_connections(self.soc)
        self.route.feedthrough = []
        for name in ('a', 'b'):
            self.soc.component_of(name).bus_interfaces[0].bus_type = 'custom'
        with self.assertRaisesRegex(ValueError, 'invalid directions'):
            expand_connections(self.soc)
