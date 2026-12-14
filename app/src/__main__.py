"""Файловая команда планировщика."""
import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter

from .methods import SPLIT_METHODS, solve
from .model import parse


def save(path, result):
    temporary = None
    try:
        with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Составить календарь подготовки к экзаменам")
    parser.add_argument("input", type=Path, help="условия задачи, JSON")
    parser.add_argument("output", type=Path, help="файл для сохранения результата")
    parser.add_argument("--strategy", choices=["expected", "guaranteed"], help="критерий расчёта")
    parser.add_argument("--method", choices=SPLIT_METHODS, default="lines",
                        help="метод расчёта отдачи: lines (ломаные) или analytic (по производной)")
    args = parser.parse_args()
    try:
        if args.input.resolve() == args.output.resolve():
            raise ValueError("вход и результат должны быть разными файлами")
        problem = parse(json.loads(args.input.read_text(encoding="utf-8")))
        if args.strategy:
            problem = replace(problem, strategy=args.strategy)
        start = perf_counter()
        result = solve(problem, args.method)
        result["log"]["seconds"] = perf_counter() - start
        save(args.output, result)
    except (ValueError, OSError, RecursionError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 2
    print(f"Критерий {result['objective']:.4f} балла. Результат: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
