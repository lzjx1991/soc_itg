import unittest
import yaml
import json
import tempfile
import shutil
from pathlib import Path
from soc_itg.design.loader import load_soc_yaml
from soc_itg.model.soc import Connection
from soc_itg.assemble import assemble

class TestConnectionLoader(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / 'workspace.yaml').write_text('repos: [outer, inner]\n')
        for name in ('outer', 'inner'):
            (self.root / name).mkdir()
        self.db = self.root / 'ipdb.json'
        self.db.write_text(json.dumps({'components': {'v:l:c:1': {'vlnv': 'v:l:c:1'}}}))

    def design(self, folder, instances, connections=None):
        path = self.root / folder / 'soc.yaml'
        path.write_text(yaml.dump({'instances': instances, 'connections': connections or []}))
        return path

    def build(self, path):
        return assemble(self.db, path, self.root / 'soc.json')

    def test_connection_syntax(self):
        path = self.design('', [], [
            'insta.a=instc.c [feedthrough instb]', 'instd.d = inste.e',
            {'a': 'instf.f', 'b': 'instg.g', 'feedthrough': ['insth']},
            'insti.i: instj.j', 'instk.k=instl.l [feedthrough m n]',
        ])
        _, _, connections, _ = load_soc_yaml(path)
        self.assertEqual([(c.a, c.b, c.feedthrough) for c in connections], [
            ('insta.a', 'instc.c', ['instb']), ('instd.d', 'inste.e', []),
            ('instf.f', 'instg.g', ['insth']), ('insti.i', 'instj.j', []),
            ('instk.k', 'instl.l', ['m', 'n']),
        ])
        self.assertEqual(connections[0].origin, f'{path}:0')

    def test_invalid_syntax(self):
        for entry in ['invalid syntax', 'a.o = ', 'a.o=b.i=c.i', 'a.o=b.i [feedthrough]',
                      '{a.o,}=b.i', {'a': 'a.o'}, {'driver': 'a.o', 'loads': []}, 7]:
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                load_soc_yaml(self.design('', [], [entry]))

    def test_hierarchical_assembly(self):
        (self.root / 'outer' / 'outer_info.yaml').write_text('vlnv: a:b:c:1\n')
        self.design('outer', [{'name': 'sub', 'vlnv': 'v:l:c:1'}], ['sub.p = i_p'])
        path = self.design('', [
            {'name': 'inst_a', 'vlnv': 'a:b:c:1', 'integrate': True},
            {'name': 'peri', 'children': [{'name': 'timer', 'vlnv': 'v:l:c:1'}]},
        ], ["inst_a.i_p = 1'b0"])
        soc = self.build(path)
        self.assertEqual([i.name for i in soc.instances], ['inst_a.sub', 'peri.timer'])
        self.assertEqual({c.a: c.b for c in soc.connections},
                         {'inst_a.i_p': "1'b0", 'inst_a.sub.p': 'inst_a.i_p'})

    def test_repo_only_recursion(self):
        path = self.design('outer', [{'name': 'a', 'repo': 'inner', 'integrate': True}])
        self.design('inner', [{'name': 'b', 'repo': 'outer', 'integrate': True}])
        with self.assertRaisesRegex(RuntimeError, 'cycle.*outer'):
            self.build(path)

    def test_sibling_reuse_and_nested_connections(self):
        (self.root / 'outer' / 'outer_info.yaml').write_text('vlnv: v:l:c:1\n')
        self.design('outer', [{'name': 'block', 'repo': 'inner', 'integrate': True}])
        self.design('inner', [{'name': n, 'vlnv': 'v:l:c:1'} for n in ('a', 'b', 'via')], [
            "{a.o, 2'b00} = b.bus", {'a': ['a.o', '0'], 'b': 'b.pair'},
            {'driver': 'a.o', 'loads': ['b.i']}, 'a.p = b.q [feedthrough via]',
            "4'hf = b.word", 'a.dbg = none',
        ])
        soc = self.build(self.design('', [
            {'name': n, 'vlnv': 'v:l:c:1', 'integrate': True} for n in ('x', 'y')
        ]))
        self.assertEqual(len(soc.instances), 6)
        self.assertFalse(any(i.integrate for i in soc.instances))
        for n, offset in [('x', 0), ('y', 6)]:
            prefix = n + '.block.'
            brace, bits, fan, via, tie, opened = soc.connections[offset:offset + 6]
            self.assertEqual(brace.a, '{' + prefix + "a.o, 2'b00}")
            self.assertEqual(brace.b, prefix + 'b.bus')
            self.assertEqual(bits.a, [prefix + 'a.o', '0'])
            self.assertEqual((fan.driver, fan.loads), (prefix + 'a.o', [prefix + 'b.i']))
            self.assertEqual(via.feedthrough, [prefix + 'via'])
            self.assertEqual((tie.a, opened.b), ("4'hf", 'none'))

    def test_unknown_references_and_duplicates(self):
        leaf = {'name': 'a', 'vlnv': 'v:l:c:1'}
        for instances, connections in [([leaf, leaf], []), ([leaf], ['a.o = missing.i']),
                                       ([leaf], ['a.o = a.i [feedthrough missing]']),
                                       ([{'name': 'a', 'repo': 'missing', 'integrate': True}], [])]:
            with self.subTest(instances=instances, connections=connections), self.assertRaises(ValueError):
                self.build(self.design('', instances, connections))

if __name__ == "__main__":
    unittest.main()
