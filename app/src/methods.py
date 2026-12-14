"""Непрерывная подзадача Пиявского и динамическое программирование по дням."""
from heapq import heappop, heappush
from math import sqrt


def best_split(subject, hours, epsilon):
    if hours == 0:
        return 0.0, 0.0, 1
    slope = max(subject.theory, subject.practice)
    intervals = []

    def reward(t):
        u = hours - t
        return subject.theory * t / (1 + t) + subject.practice * u / (1 + u)

    def push(left, right, fl, fr):
        upper = (fl + fr + slope * (right - left)) / 2
        heappush(intervals, (-upper, left, right, fl, fr))

    fl, fr = reward(0), reward(hours)
    best, theory = (fl, 0.0) if fl >= fr else (fr, float(hours))
    push(0, hours, fl, fr)
    trials = 2
    while -intervals[0][0] > best + epsilon:
        _, left, right, fl, fr = heappop(intervals)
        point = (left + right) / 2 + (fr - fl) / (2 * slope)
        value = reward(point)
        trials += 1
        if value > best:
            best, theory = value, point
        push(left, point, fl, value)
        push(point, right, value, fr)
    return best, theory, trials


def allocations(subjects, day, budget, prefix=()):
    if len(prefix) == len(subjects):
        yield prefix
        return
    limit = budget if day <= subjects[len(prefix)].deadline else 0
    for hours in range(limit + 1):
        yield from allocations(subjects, day, budget - hours, prefix + (hours,))


def analytic_split(subject, hours, epsilon):
    """Точное решение для рациональной кривой насыщения."""
    a, b = sqrt(subject.theory), sqrt(subject.practice)
    theory = min(hours, max(0.0, ((1 + hours) * a - b) / (a + b)))
    practice = hours - theory
    score = subject.theory * theory / (1 + theory) + subject.practice * practice / (1 + practice)
    return score, theory, 1


SPLIT_METHODS = {"lines": best_split, "analytic": analytic_split}


def solve(problem, method="lines"):
    split_method = SPLIT_METHODS[method]
    tables = [[split_method(s, h, problem.epsilon)
               for h in range(sum(problem.days[:s.deadline]) + 1)] for s in problem.subjects]
    zero = (0,) * len(tables)
    layers = [{zero: None}]
    transitions = 0
    for day, budget in enumerate(problem.days, 1):
        choices = list(allocations(problem.subjects, day, budget))
        following = {}
        for state in layers[-1]:
            for delta in choices:
                target = tuple(a + b for a, b in zip(state, delta))
                following.setdefault(target, state)
        transitions += len(layers[-1]) * len(choices)
        layers.append(following)

    best = -1
    for state in layers[-1]:
        rewards = [table[h][0] for table, h in zip(tables, state)]
        scores = [s.wellness * sum(r * k for r, k in zip(rewards, s.ticket))
                  for s in problem.scenarios]
        expected = sum(s.probability * score for s, score in zip(problem.scenarios, scores))
        value = expected if problem.strategy == "expected" else min(scores)
        if value > best:
            best, winner, outcomes = value, state, scores
    state = winner
    calendar = []
    for layer in reversed(layers[1:]):
        prev = layer[state]
        calendar.append([a - b for a, b in zip(state, prev)])
        state = prev
    calendar.reverse()
    split = []
    for s, table, hours in zip(problem.subjects, tables, winner):
        reward, theory, _ = table[hours]
        split.append(dict(name=s.name, hours=hours, theory=theory, practice=hours-theory,
                          base_score=reward))
    checks = {
        "budgets": all(sum(row) <= b for row, b in zip(calendar, problem.days)),
        "deadlines": all(h == 0 or day <= s.deadline for day, row in enumerate(calendar, 1)
                         for s, h in zip(problem.subjects, row)),
        "integer_hours": all(type(h) is int and h >= 0 for row in calendar for h in row),
        "balance": all(sum(col) == h and 0 <= t["theory"] <= h
                       for col, h, t in zip(zip(*calendar), winner, split)),
    }
    if not all(checks.values()):
        raise RuntimeError("Нарушена допустимость восстановленного плана")
    return dict(method=method, strategy=problem.strategy, objective=best, calendar=calendar, subjects=split,
                scenario_scores={s.name: v for s, v in zip(problem.scenarios, outcomes)},
                error_bound=len(tables)*problem.epsilon, checks=checks,
                log=dict(states=[len(layer) for layer in layers], transitions=transitions,
                         trials=sum(cell[2] for table in tables for cell in table)))
