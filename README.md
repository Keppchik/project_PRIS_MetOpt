# План подготовки к экзаменам

Вариант 8 · Методы оптимизации и Проектирование информационных систем

Локальный решатель составляет расписание по дневным бюджетам времени, отдаче подготовки и срокам экзаменов. Один репозиторий объединяет математическую модель, проект информационной системы и реализацию на Python.

## Содержание

- [Анализ предметной области](docs/01_analysis.md)
- [Математическая постановка](docs/02_formulation.md)
- [Схема решения](docs/03_solution_scheme.md)
- [Алгоритмы](docs/04_algorithm.md)
- [Приложение и инструкция](app/README.md)
- [Расчёт и проверка](docs/05_example.md)
- [Заключение](docs/06_conclusion.md)
- Проект информационной системы ([PDF](docs/design/design-document.pdf), [Markdown](docs/design/design-document.md))

## Быстрый запуск из корня

```sh
python3 -m app.src app/data/session.json result.json
python3 -m unittest discover -s app/tests -v
```

Требуется Python 3.10 или новее. Результат и журнал расчёта сохраняются вместе в result.json.
