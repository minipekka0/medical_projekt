# Doctor Shift Scheduler: documentation

| | |
|---|---|
| Author | *[your name]*, *[your e-mail]* |
| School | *[school name]*, subject PV, December 2026 |

## 1. Files

| File | What is inside |
|---|---|
| `src/rules.py` | loads the JSON rules and decides if a team can work a shift |
| `src/scheduler.py` | the search and the worker processes |
| `src/app.py` | the window (class `App`), it controls the workers |

## 2. Search

A schedule is a list of teams, one team per shift: Monday day, Monday night, Tuesday day...
`search` fills the shifts one by one. For every shift it tries all teams that do not break a rule and continues
with the next shift (backtracking). A wrong team is refused at once, so the program does not try everything.

## 3. Parallel work

```mermaid
flowchart LR
    App[App: window] -->|tasks| W[Worker 1 ... Worker N]
    W -->|results| App
    App -->|running: pause and resume| W
    W -->|found, found_by, tasks_done| App
```

`split_work` fills the first few shifts in all allowed ways. Each of these beginnings is one task.
All beginnings are different, so no work is done twice. A worker that finishes takes another task from the queue.

| Shared object | Type | Why |
|---|---|---|
| `tasks` | Queue | every task is taken by exactly one worker |
| `results` | Queue | found schedules for the window |
| `running` | Event | Pause clears it and the workers sleep in `wait()`, Resume sets it |
| `found` | Value with a lock | two workers cannot change it at once, so the count and the limit are exact |
| `found_by`, `tasks_done` | Array | each worker writes only its own place, Status reads them |

Why processes and not threads: Python threads take turns because of the GIL, processes really run at the same time.

The window checks the workers every 200 ms and never waits for them, so it cannot freeze.
Quit, Restart, the limit and the timeout end the processes with `terminate()`.

## 4. Errors

| Situation | What happens |
|---|---|
| Missing file, wrong rule or number | a message, nothing starts |
| Not enough doctors on some day | the program says which day, without searching |
| A doctor may work 24 hours | a warning |
| A worker process crashes | the search ends and the result is marked as not complete |
| The computer crashes | the logs stay, every line is written to the disk immediately (`fsync`) |
| Two programs run at once | file names contain the time and the process number, so they do not mix |

## 5. Tests

| Test | How we know the result is right |
|---|---|
| VO1 has 4 schedules | by hand: 2 possibilities each day, 2 × 2 = 4 |
| VT2, first 4 days | the same schedules as trying all 5^8 possibilities with separately written rules |
| Tasks | all tasks together give the same schedules as one search |
| O4V | Hana has a day shift every week |
| R5X | impossible, 4 doctors are needed on Friday and only 2 are available |
| VU3 with 4 workers | exactly 10 schedules for limit 10 |

The whole VT2 has 4 066 278 schedules.

## 6. Limitations

* Only the first 1000 schedules are saved, the others are only counted.
* The quick check finds only days with too few doctors. With other impossible rules the search can take very long,
  so a time limit is useful.
* Rules cannot be changed during a search. Edit the file and press Restart.

## 7. Licence

MIT. Only the Python standard library is used. The rules are a model, not real labour law.
