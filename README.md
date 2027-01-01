# Doctor Shift Scheduler

School project (PV). The program finds schedules of 12-hour day and night shifts for doctors in a hospital.
It searches in several processes at once. How it works inside: [doc/documentation.md](doc/documentation.md).

Author: Matouš Tůma, SPŠE Ječná. Licence: [MIT](LICENSE).

## Start

You need only Python 3.8 or newer. Double-click `bin/run.bat`, or run `python src/app.py`.

## Use

1. Choose a file with rules. Examples are in `rules/`, you can edit them in Notepad.
2. Choose what to find: all schedules, a given number of schedules, or as many as possible in a given time.
3. Choose the number of worker processes. The best is the number of processor cores.
4. Press **Start**.

| Button | What it does |
|---|---|
| Status | shows what every worker process is doing |
| Pause / Resume | stops the search for a while / continues |
| Restart | reads the rules again and starts from the beginning |
| Excel | saves the schedules of the last search as a coloured Excel table and opens it |
| Quit | ends the program and all its processes |

Found schedules are saved in `results/`, records of what every process did are in `logs/`.

## Rules

```json
{
  "days": 7,
  "day_need": 2,
  "night_need": 2,
  "skill_need": {"surgery": 1},
  "doctors": [
    {"name": "Adam", "skills": ["surgery"], "off": ["Mon", "weekend night"]},
    {"name": "David", "min_shifts": 2, "max_shifts": 8}
  ],
  "only_with": {"David": ["Adam"]}
}
```

The example only shows the format, a real hospital needs more doctors. All rules and their allowed values are in [doc/documentation.md, chapter 6](doc/documentation.md#6-configuration).

## Tests

Double-click `bin/run_tests.bat`, or run `python -m unittest discover -s test -v` in the project folder.
