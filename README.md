# Doctor Shift Scheduler

School project (PV). The program finds schedules of 12-hour day and night shifts for doctors in a hospital.
It searches in several processes at once. How it works inside: [doc/documentation.md](doc/documentation.md).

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

Required are `days`, `day_need`, `night_need` and `doctors` with `name`. Everything else is optional.

| Rule for the hospital | Meaning |
|---|---|
| `start_day` | first day of the schedule, default `"Mon"` |
| `weekend_day_need`, `weekend_night_need` | different number of doctors on Saturday and Sunday |
| `skill_need` | how many doctors with the skill must be on every shift |
| `no_day_after_night` | `true` = no day shift right after a night shift |
| `allow_24_hours` | `true` = a doctor may work both shifts of one day |
| `only_with` | the doctor works only together with at least one of these doctors |
| `never_together` | `["Eva", "Filip"]` or only sometimes: `["Eva", "Filip", "weekday"]` |

| Rule for one doctor | Meaning |
|---|---|
| `off` | when the doctor cannot work |
| `skills` | list of skills |
| `prefers` | `"day"` or `"night"`, only a wish: the doctor is tried first |
| `min_shifts`, `max_shifts` | for the whole schedule |
| `min_day_shifts_per_week` | for every 7 days from the start |
| `max_days_in_row`, `max_nights_in_row` | longest row without a break |

Time in `off` and `never_together`: `all`, `weekday`, `weekend`, `Mon` to `Sun`, `5` (the 5th day) or `8-14`.
Add ` day` or ` night` for only one kind of shift, for example `"1-14 night"`.

## Tests

Double-click `bin/run_tests.bat`, or run `python -m unittest discover -s test -v` in the project folder.
