import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from soc_itg.feedthrough import MissingPortError
from soc_itg.generators.netlist_emit import emit_netlist
from soc_itg.model.ir import BusInterface, Component, Port
from soc_itg.model.soc import AddressRegion, Connection, Instance, SoC
from soc_itg.pipeline import compile_design


class TestCompileDesign(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.build = self.root / 'build'
        self.src = Component(vlnv='v:l:source:1', ports=[Port(name='q', direction='out')])
        self.dst = Component(vlnv='v:l:sink:1', ports=[Port(name='d')])
        self.soc = SoC(
            instances=[Instance(name='src', vlnv=self.src.vlnv),
                       Instance(name='sub.a', vlnv=self.dst.vlnv),
                       Instance(name='sub.b', vlnv=self.dst.vlnv)],
            components={c.vlnv: c for c in (self.src, self.dst)},
            connections=[Connection(driver='src.q', loads=['sub.a.d', 'sub.b.d'], origin='soc:8')],
        )

    def read(self, name):
        return json.loads((self.build / name).read_text())

    def test_nested_fanout(self):
        modules = compile_design(self.root, self.soc, None, None)
        self.assertEqual(set(modules), {'top', 'sub_wrapper'})
        wire, = modules['sub_wrapper'].nets
        self.assertEqual({ep.instance for ep in wire.endpoints if ep.instance}, {'a', 'b'})
        self.assertEqual({ep.instance for ep in modules['top'].nets[0].endpoints}, {'src', 'sub'})
        report = self.read('connection_report.json')
        self.assertEqual(report['connections'][0]['origin'], 'soc:8')
        self.assertEqual(report['modules']['sub_wrapper']['nets'], [wire.model_dump()])
        self.assertEqual(self.read('findings.json'), {'schema_version': 1, 'findings': []})

    def test_nested_fanout_iverilog(self):
        modules = compile_design(self.root, self.soc, None, None)
        rtl = self.root / 'fanout.v'
        stubs = "module source(output q); assign q = 1'b1; endmodule\nmodule sink(input d); endmodule\n"
        rtl.write_text(stubs + '\n'.join(emit_netlist(nl) for nl in modules.values()), encoding='utf-8')
        subprocess.run(['iverilog', '-g2001', '-tnull', '-s', 'top', rtl], check=True, cwd=self.root)

    def test_missing_required_input_clears_stale_outputs(self):
        compile_design(self.root, self.soc, None, None)
        (self.build / 'connectivity.json').write_text('{}')
        (self.build / 'feedthrough_requests.json').write_text('[]')
        self.soc.connections[0].loads.pop()
        with self.assertRaisesRegex(ValueError, 'UNCONNECTED_INPUT'):
            compile_design(self.root, self.soc, None, None)
        findings = self.read('findings.json')['findings']
        self.assertTrue(any(f['module'] == 'sub_wrapper' and 'b.d' in f['msg'] for f in findings))
        for name in ('connection_report.json', 'connectivity.json', 'feedthrough_requests.json'):
            self.assertFalse((self.build / name).exists())

    def test_prechecks_report_both_errors(self):
        self.soc.instances.append(Instance(name='unknown'))
        self.soc.address_map.append(AddressRegion(region='x', base='invalid', size='1'))
        with self.assertRaises(ValueError):
            compile_design(self.root, self.soc, None, None)
        self.assertEqual({f['code'] for f in self.read('findings.json')['findings']},
                         {'INST_NO_COMPONENT', 'ADDR_BAD'})

    def test_missing_hop_requests(self):
        self.src.bus_interfaces = [BusInterface(name='bus', mode='master', port_maps={'D': 'q'})]
        self.dst.bus_interfaces = [BusInterface(name='bus', mode='slave', port_maps={'D': 'd'})]
        self.soc.connections = [Connection(a='src.bus', b='sub.a.bus', feedthrough=['sub.b'])]
        with self.assertRaises(MissingPortError) as caught:
            compile_design(self.root, self.soc, None, None)
        self.assertEqual(self.read('feedthrough_requests.json'), caught.exception.requests)
        self.assertEqual(self.read('findings.json')['findings'][0]['level'], 'error')
