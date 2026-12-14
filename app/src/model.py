"""Входная модель календаря и сценариев."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Subject:
    name: str
    deadline: int
    theory: float
    practice: float


@dataclass(frozen=True)
class Scenario:
    name: str
    probability: float
    wellness: float
    ticket: tuple


@dataclass(frozen=True)
class Problem:
    days: tuple
    subjects: tuple
    scenarios: tuple
    strategy: str
    epsilon: float


def fields(obj, names, path):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"{path}: ожидаются поля {names}")


def number(value, low, high, path, integer=False):
    if type(value) not in ((int,) if integer else (int, float)) or not low <= value <= high:
        raise ValueError(f"{path}: ожидается {'целое ' if integer else ''}число от {low} до {high}")
    return value


def sequence(value, low, high, path):
    if not isinstance(value, list) or not low <= len(value) <= high:
        raise ValueError(f"{path}: требуется массив длины {low}–{high}")
    return value


def name(obj, seen, path):
    value = obj["name"]
    if not isinstance(value, str) or not value.strip() or value != value.strip() or value in seen:
        raise ValueError(f"{path}.name: требуется уникальное имя без крайних пробелов")
    seen.add(value)
    return value


def fraction(value, path):
    number(value, 0, 1, path)
    if value == 0:
        raise ValueError(f"{path}: требуется положительный множитель")
    return value


def parse(obj):
    fields(obj, "days subjects scenarios strategy epsilon", "задача")
    days = tuple(number(v, 0, 8, f"days[{i}]", True)
                 for i, v in enumerate(sequence(obj["days"], 1, 7, "days")))
    if sum(days) > 18:
        raise ValueError("days: суммарный бюджет превышает 18 часов")
    subjects, seen = [], set()
    for i, item in enumerate(sequence(obj["subjects"], 1, 3, "subjects")):
        path = f"subjects[{i}]"
        fields(item, "name deadline theory practice", path)
        subjects.append(Subject(name(item, seen, path),
                                number(item["deadline"], 1, len(days), path + ".deadline", True),
                                number(item["theory"], 0.01, 100, path + ".theory"),
                                number(item["practice"], 0.01, 100, path + ".practice")))
    scenarios, seen = [], set()
    for i, item in enumerate(sequence(obj["scenarios"], 1, 8, "scenarios")):
        path = f"scenarios[{i}]"
        fields(item, "name probability wellness ticket", path)
        ticket = sequence(item["ticket"], len(subjects), len(subjects), path + ".ticket")
        scenarios.append(Scenario(name(item, seen, path),
                                  fraction(item["probability"], path + ".probability"),
                                  fraction(item["wellness"], path + ".wellness"),
                                  tuple(fraction(v, path + ".ticket") for v in ticket)))
    if abs(sum(s.probability for s in scenarios) - 1) > 1e-12:
        raise ValueError("scenarios: сумма вероятностей должна равняться 1")
    if obj["strategy"] not in ("expected", "guaranteed"):
        raise ValueError("strategy: выберите expected или guaranteed")
    return Problem(days, tuple(subjects), tuple(scenarios), obj["strategy"],
                   number(obj["epsilon"], 0.005, 1, "epsilon"))
