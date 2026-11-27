import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from proof_loop import Problem, Run, Scripted, StopRun, load


EXAMPLES = Path(__file__).resolve().parents[1] / 'examples'


class RecordingBackend(Scripted):
    def __init__(self, path):
        super().__init__(path)
        self.inputs = {}

    def call(self, task_id, role, payload):
        self.inputs[task_id] = payload
        return super().call(task_id, role, payload)


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'run'
        self.problem = Problem.read(EXAMPLES / 'sqrt2.json')
        self.backend = RecordingBackend(EXAMPLES / 'sqrt2-scripted.json')

    def run_loop(self, *, calls=12, rounds=3, resume=False):
        return Run(self.root, self.problem, self.backend, 3, rounds, calls, resume).execute()

    def test_revision_and_fresh_review_use_the_same_original_problem(self):
        result = self.run_loop()
        self.assertEqual(result['status'], 'model_reviewed')
        self.assertEqual(result['reviewed_version'], 2)
        self.assertEqual(result['attempts'], 8)
        self.assertEqual(self.backend.inputs['critic-01']['draft'], self.backend.replies['author-01'])
        self.assertEqual(self.backend.inputs['author-02']['feedback'], self.backend.replies['critic-01'])
        for name in ('critic-02', 'audit-02'):
            self.assertEqual(self.backend.inputs[name], {'statement': self.problem.statement, 'draft': result['draft']})
        self.assertEqual(set(self.backend.inputs['explore-02']), {'statement', 'route'})

    def test_final_review_vetoes_acceptance(self):
        self.backend.replies['audit-02'] = {'verdict': 'revise', 'feedback': 'A material gap remains.'}
        result = self.run_loop(rounds=2)
        self.assertEqual(result['status'], 'unresolved')
        self.assertEqual(result['last_review']['verdict'], 'revise')

    def test_budget_counts_attempts_and_survives_resume(self):
        with self.assertRaisesRegex(StopRun, 'call budget exhausted'):
            self.run_loop(calls=4)
        with self.assertRaisesRegex(StopRun, 'call budget exhausted'):
            self.run_loop(calls=4, resume=True)
        events = [json.loads(line) for line in (self.root / 'attempts.jsonl').read_text().splitlines()]
        self.assertEqual(len(events), 4)
        self.assertTrue((self.root / 'steps' / 'author-01.json').is_file())
        self.assertFalse((self.root / 'result.json').exists())

    def test_resume_does_not_reask_failed_explorer_after_author_work(self):
        route = self.backend.replies.pop('explore-02')
        critic = self.backend.replies.pop('critic-01')
        with self.assertRaisesRegex(StopRun, 'no scripted reply for critic-01'):
            self.run_loop()
        first = load(self.root / 'proposals.json')
        self.assertEqual(first[1]['status'], 'unresolved')
        self.backend.inputs.clear()
        self.backend.replies['critic-01'] = critic
        self.backend.replies['explore-02'] = route
        resumed = self.run_loop(resume=True)
        self.assertEqual(resumed['status'], 'model_reviewed')
        self.assertNotIn('explore-02', self.backend.inputs)
        self.assertEqual(first, load(self.root / 'proposals.json'))

    def test_changed_question_cannot_reuse_cached_acceptance(self):
        self.run_loop()
        self.problem = Problem('Show 1=0.', self.problem.routes)
        with self.assertRaisesRegex(StopRun, 'same problem'):
            self.run_loop(resume=True)
