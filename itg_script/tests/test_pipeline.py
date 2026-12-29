import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from soc_itg.cli.main import main
from soc_itg.model.soc import SoC


class TestPipeline(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.child = self.root / 'child'
        build = self.child / 'build'
        build.mkdir(parents=True)
        (build / 'soc.json').write_text(SoC().model_dump_json())
        repo = SimpleNamespace(name='root', path=self.root)
        child = SimpleNamespace(name='child', path=self.child)
        plan = patch('soc_itg.integrate.plan_integration', return_value=(None, repo, [child, repo]))
        self.plan = plan.start()
        self.addCleanup(plan.stop)
        self.steps = {}
        for stage in ('parse', 'assemble', 'pinmux', 'topcsr', 'crg', 'connect', 'generate', 'filelist'):
            stub = patch('soc_itg.cli.main.cmd_' + stage, autospec=True, return_value=0)
            self.steps[stage] = stub.start()
            self.addCleanup(stub.stop)

    def test_itg_restores_project_after_success(self):
        workspace, repo, targets = self.plan.return_value
        self.plan.return_value = (workspace, repo, targets[:1])
        seen = []

        def finish(args):
            seen.append(args.project)
            return 0

        self.steps['filelist'].side_effect = finish
        self.assertEqual(main(['-C', str(self.root), 'itg']), 0)
        self.assertEqual(seen, [str(self.child)])
        self.assertEqual(self.steps['filelist'].call_args.args[0].project, str(self.root))

    def test_pipeline_failure_propagation(self):
        with patch('soc_itg.cli.main.compile_design', side_effect=ValueError('fail')) as compile_mock:
            self.assertEqual(main(['-C', str(self.root), 'itg']), 1)
        compile_mock.assert_called_once_with(self.child, SoC(), None, None)
        self.steps['connect'].assert_not_called()
        self.steps['parse'].assert_called_once()
        self.assertEqual(self.steps['parse'].call_args.args[0].project, str(self.root))

    def test_itg_stops_on_first_failure(self):
        seen = []

        def fail_assemble(args):
            seen.append(args.project)
            return 7

        self.steps['assemble'].side_effect = fail_assemble
        self.assertEqual(main(['-C', str(self.root), 'itg']), 7)
        self.assertEqual(seen, [str(self.child)])
        self.steps['parse'].assert_called_once()
        self.steps['pinmux'].assert_not_called()
        self.assertEqual(self.steps['assemble'].call_args.args[0].project, str(self.root))
