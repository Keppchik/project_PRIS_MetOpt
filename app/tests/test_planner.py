import json
import math
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from itertools import product
from pathlib import Path

from app.src.methods import best_split, solve
from app.src.model import Subject, parse


ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "app/data/session.json"


def exact(subject, h):
    # Производные двух слагаемых равны во внутреннем максимуме.
    a, b = math.sqrt(subject.theory), math.sqrt(subject.practice)
    t = min(h, max(0, ((1 + h) * a - b) / (a + b)))
    return subject.theory * t / (1 + t) + subject.practice * (h - t) / (1 + h - t)


def exhaustive(problem):
    choices = []
    for day, budget in enumerate(problem.days, 1):
        choices.append([row for row in product(range(budget + 1), repeat=len(problem.subjects))
                        if sum(row) <= budget and all(day <= s.deadline or h == 0
                                                      for s, h in zip(problem.subjects, row))])
    best = 0
    for calendar in product(*choices):
        rewards = [exact(s, sum(col)) for s, col in zip(problem.subjects, zip(*calendar))]
        scores = [s.wellness * sum(r * k for r, k in zip(rewards, s.ticket))
                  for s in problem.scenarios]
        weighted = sum(s.probability * score for s, score in zip(problem.scenarios, scores))
        best = max(best, weighted if problem.strategy == "expected" else min(scores))
    return best


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads(SAMPLE.read_text(encoding="utf-8"))
        self.problem = parse(self.raw)

    def test_manual(self):
        score, theory, _ = best_split(Subject("Экзамен", 1, 12, 12), 2, 0.02)
        self.assertAlmostEqual(score, 12)
        self.assertEqual(theory, 1)

    def test_boundary_split(self):
        for a, b in [(100, 0.01), (0.01, 100)]:
            s = Subject("Экзамен", 1, a, b)
            score, _, _ = best_split(s, 1, 0.005)
            self.assertAlmostEqual(score, exact(s, 1))

    def test_reference(self):
        for strategy in ["expected", "guaranteed"]:
            p = replace(self.problem, strategy=strategy)
            result = solve(p)
            gap = exhaustive(p) - result["objective"]
            self.assertGreaterEqual(gap, -1e-10)
            self.assertLessEqual(gap, result["error_bound"])
            for i, subject in enumerate(p.subjects):
                self.assertEqual(sum(row[i] for row in result["calendar"][subject.deadline:]), 0)
            for row, budget in zip(result["calendar"], p.days):
                self.assertLessEqual(sum(row), budget)
            self.assertTrue(all(result["checks"].values()))

    def test_method_choice(self):
        for strategy in ["expected", "guaranteed"]:
            problem = replace(self.problem, strategy=strategy)
            report = solve(problem, "analytic")
            self.assertEqual(report["method"], "analytic")
            self.assertAlmostEqual(report["objective"], exhaustive(problem))

    def test_zero(self):
        result = solve(replace(self.problem, days=(0, 0, 0)))
        self.assertEqual(result["objective"], 0)
        self.assertEqual(result["log"]["states"], [1, 1, 1, 1])

    def test_repeat(self):
        self.assertEqual(solve(self.problem), solve(self.problem))

    def test_validation(self):
        for key, value in [("days", [True]), ("days", [8, 8, 8]), ("epsilon", float("nan")),
                           ("strategy", "mean"), ("subjects", [])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                parse(dict(self.raw, **{key: value}))
        self.raw["scenarios"][0]["probability"] = 0.1
        with self.assertRaisesRegex(ValueError, "сумма"):
            parse(self.raw)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "report.json"
            cmd = [sys.executable, "-m", "app.src"]
            run = subprocess.run(cmd + [str(SAMPLE), str(out), "--strategy", "guaranteed", "--method", "analytic"],
                                 cwd=ROOT, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            previous = out.read_bytes()
            report = json.loads(previous)
            self.assertEqual(report["strategy"], "guaranteed")
            self.assertEqual(report["method"], "analytic")
            self.assertGreaterEqual(report["log"]["seconds"], 0)
            bad = Path(folder) / "bad.json"
            bad.write_text("{", encoding="utf-8")
            for src, dst in [(bad, out), (out, out), (SAMPLE, Path(folder)/"missing"/"out")]:
                run = subprocess.run(cmd + [str(src), str(dst)], cwd=ROOT, capture_output=True)
                self.assertEqual(run.returncode, 2)
                self.assertIn("Ошибка", run.stderr.decode())
                self.assertEqual(out.read_bytes(), previous)
