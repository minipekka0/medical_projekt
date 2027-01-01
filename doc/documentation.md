# Doctor Shift Scheduler: documentation

| | |
|---|---|
| Author | Matouš Tůma |
| Contact | matous.tuma08@gmail.com |
| School | SPŠE Ječná |
| Date | 1 January 2027 |
| Type | School project, subject PV |

## 1. Requirements

The program plans 12-hour day and night shifts for doctors. Hospitals have different numbers of doctors and different
rules, so nothing about a particular hospital is written in the code. This is what the user can do:

| No. | Requirement | Where |
|---|---|---|
| R1 | describe the hospital, the doctors and their rules | JSON file, chapter 6 |
| R2 | find all schedules, a given number, or as many as possible in a given time | setting Find |
| R3 | choose the number of worker processes | setting Worker processes |
| R4 | start the search (nothing is computed before that) | button Start |
| R5 | see what every worker is doing | button Status |
| R6 | stop the search for a while and continue | buttons Pause, Resume |
| R7 | start again from the beginning, or end everything at once | buttons Restart, Quit |
| R8 | read the results and the history after the program ends | folders `results/`, `logs/` |
| R9 | open the found schedules as a table in Excel | button Excel |

The search also has to run in parallel on several processor cores without doing the same work twice, and the window has to
respond the whole time.

## 2. Architecture

The code is split into four files:

| File | What is inside |
|---|---|
| `src/rules.py` | loads the JSON rules and decides if a team can work a shift |
| `src/scheduler.py` | the search and the worker processes |
| `src/excel.py` | saves schedules as an Excel file |
| `src/app.py` | the window (class `App`), which controls the workers |

The first diagram shows which file uses which, and which folders they work with:

![Files of the program](img/module_diagram.png)

`App` is the only class. The other files contain just functions, so the class diagram shows them as modules:

![Class diagram](img/class_diagram.png)

While a search is running, the window and the workers exchange this data:

![Processes and shared data](img/processes.png)

### Search

A schedule is a list of teams in the order Monday day, Monday night, Tuesday day and so on. The function `search` fills it
from the first shift using backtracking. It takes a team that does not break any rule, moves on to the next shift, and when
it has tried everything there, it comes back and takes another team. Because a team that breaks a rule is skipped right
away, the program never looks at the schedules that would start with it.

### Parallel work

Before the workers start, `split_work` fills the first few shifts in all allowed ways. Each of these beginnings is one task
in a queue. A worker takes a task, finds all schedules with that beginning and then takes the next one. No two tasks have
the same beginning, so two workers can never find the same schedule.

The processes share these objects:

| Shared object | Type | What it is for |
|---|---|---|
| `tasks` | Queue | every task is taken by exactly one worker |
| `results` | Queue | the workers send found schedules to the window |
| `running` | Event | Pause clears it and the workers sleep in `wait()` until Resume sets it again |
| `found` | Value with a lock | two workers cannot change it at once, so the count and the limit are exact |
| `found_by`, `tasks_done` | Array | each worker writes only to its own place and Status reads them |

The workers are processes because Python threads take turns (the GIL lets only one of them run Python code at a time),
so threads would not make the search faster.

The window looks at the workers every 200 ms and does not wait for them, so the buttons work even during a long search.
When the user presses Quit or Restart, or when the limit or the time runs out, the processes are ended with `terminate()`.

## 3. How the program runs

This is what happens in a usual search, from pressing Start to the result:

![Sequence diagram of a usual search](img/sequence_diagram.png)

The state diagram shows which button or event moves the program from one state to another. Restart in the state running
starts the same search from the beginning, and the button Excel works only after a search has ended:

![State diagram of the program](img/state_diagram.png)

## 4. Interfaces and dependencies

| What | Version | Used for |
|---|---|---|
| Python | 3.8 or newer | runs the program |
| Standard library (`tkinter`, `multiprocessing`, `json`, `zipfile`, ...) | part of Python | window, processes, rules, Excel file |
| Excel or another program for `.xlsx` files | optional | viewing the exported schedules |

The program does not use any third-party libraries, external services, database or network.

## 5. Installation and use

Only Python has to be installed. [README.md](../README.md) describes how to start the program and what the buttons do.

## 6. Configuration

The search is set up in the window:

| Setting | Allowed values | Default |
|---|---|---|
| Rules | path to a JSON file | `rules/vo1.json` |
| Find: all schedules | | chosen |
| Find: this many schedules | whole number, `0` = no limit | `10` |
| Find: as many as possible in seconds | number, `0` = no limit | `30` |
| Worker processes | whole number, 1 or more | number of processor cores |

The hospital and its doctors are described in a JSON file. There is a short example in [README.md](../README.md#rules)
and five complete files in the folder `rules/`.

| Rule for the hospital | Required | Allowed values | Meaning |
|---|---|---|---|
| `days` | yes | whole number, 1 or more | length of the schedule |
| `day_need`, `night_need` | yes | whole number | doctors on every day / night shift |
| `doctors` | yes | list, see the next table | all doctors |
| `start_day` | no, `"Mon"` | `"Mon"` to `"Sun"` | first day of the schedule |
| `weekend_day_need`, `weekend_night_need` | no | whole number | different number of doctors on Saturday and Sunday |
| `skill_need` | no | `{"surgery": 1}` | how many doctors with the skill must be on every shift |
| `no_day_after_night` | no, `false` | `true`, `false` | `true` = no day shift right after a night shift |
| `allow_24_hours` | no, `false` | `true`, `false` | `true` = a doctor may work both shifts of one day |
| `only_with` | no | `{"David": ["Adam", "Gabriela"]}` | David works only together with at least one of them |
| `never_together` | no | `[["Eva", "Filip"]]` or `[["Eva", "Filip", "weekday"]]` | the two doctors never share a shift (in the given time) |

| Rule for one doctor | Required | Allowed values | Meaning |
|---|---|---|---|
| `name` | yes | text, different for every doctor | name of the doctor |
| `off` | no | list of times, see below | when the doctor cannot work |
| `skills` | no | list of texts | what the doctor is qualified for |
| `prefers` | no | `"day"`, `"night"` | only a wish: the doctor is tried first |
| `min_shifts`, `max_shifts` | no | whole number | for the whole schedule |
| `min_day_shifts_per_week` | no | whole number | for every 7 days from the start |
| `max_days_in_row`, `max_nights_in_row` | no | whole number | longest row without a break |

A time in `off` and `never_together` can be `all`, `weekday`, `weekend`, a day from `Mon` to `Sun`, a day number such as `5`,
or a range such as `8-14`. With ` day` or ` night` at the end it applies only to that kind of shift, for example
`"1-14 night"`.

Two more values can be changed only in the code, at the top of `src/scheduler.py`. `MAX_SAVED` is the number of schedules
that are saved (1000) and `TASKS_PER_WORKER` is how many tasks are prepared for one worker (20).

## 7. Input and output files

| File | Format | Content |
|---|---|---|
| `rules/*.json` | input, JSON, UTF-8 | the rules from chapter 6 |
| `results/<run>.txt` | output, text, UTF-8 | number of schedules, why the search ended, at most 1000 schedules as tables |
| `results/<run>.xlsx` | output, Excel, made by the button Excel | the same schedules as coloured tables |
| `logs/<run>_main.log` | output, text, UTF-8 | what the user did and how the search ended |
| `logs/<run>_workerN.log` | output, text, UTF-8 | tasks of one worker: time, process number, text |

`<run>` stands for the date, the time and the process number. If a required item is missing in the rules, the program shows
a message and does not start the search. Items it does not know are ignored.

The Excel file has one sheet called Schedules with the schedules below each other. Each schedule has a header with its
number and the titles Day shift (yellow) and Night shift (blue). Below it there is a row for every day with the names of the
doctors. The last row says how many shifts each doctor has. An `.xlsx` file is a ZIP archive with XML files inside, so
`src/excel.py` writes it with the standard library.

## 8. Errors

| Situation | What happens |
|---|---|
| Missing file, wrong rule or number | the program shows a message and does not start the search |
| Not enough doctors on some day | the program says which day it is and does not search |
| A doctor may work 24 hours | the program shows a warning and continues |
| A worker process crashes | the search ends and the result is marked as not complete |
| The computer crashes | the logs are kept, because every line is written to the disk immediately (`fsync`) |
| Two programs run at once | file names contain the time and the process number, so they do not mix |
| Excel pressed during a search or when nothing was found | the program shows a message and does not save anything |
| The Excel file cannot be saved, for example because it is open in Excel | the program shows a message; close the file and press Excel again |
| The Excel file cannot be opened automatically | the file is saved and the message says to open it from `results/` |

The program has no error codes of its own. It shows the Python error, and the most common ones mean:

| Message contains | Solution |
|---|---|
| `FileNotFoundError` | the path is wrong, so choose the file with Browse |
| `JSONDecodeError` | the file is not valid JSON (usually a missing comma, quote or bracket); the message says on which line |
| `KeyError('days')` | the required rule named in the message is missing and has to be added |
| `ValueError` | a wrong number in the window, or an unknown day or time in the file |

After correcting the file, press Start again. If a worker crashed, its error is in the console window and the search can be
started again with Restart.

## 9. Tests

The automatic tests are started with `bin/run_tests.bat`. There are 7 of them and all passed on 1 January 2027, on Linux and on Windows.

| Test | How we know the result is right | Requirement |
|---|---|---|
| VO1 has 4 schedules | counted by hand: 2 possibilities each day, 2 × 2 = 4 | R1, R2 |
| VT2, first 4 days | the same schedules as trying all 5^8 possibilities with separately written rules | R1, R2 |
| Dividing the work into tasks | all tasks together give the same schedules as one search | no work twice |
| O4V | Hana has a day shift every week | R1 |
| R5X | no schedule can exist, because 4 doctors are needed on Friday and only 2 are available | R1 |
| VU3 with 4 workers | exactly 10 schedules for limit 10 | R2, R3 |
| Excel file | the file is read back and has every shift and the right numbers of shifts, also with the character `<` in a name | R9 |

The whole week of VT2 has 4 066 278 schedules.

The automatic tests do not cover the window. It was checked separately on 1 January 2027 on Linux with Python 3.12
and 4 workers:

| What was done | Result | Requirement |
|---|---|---|
| program opened | no worker process and no result exists before Start | R4 |
| Status during VT2 | state, tasks and found schedules of all 4 workers | R5 |
| Pause, then Resume | the number of schedules did not change during the pause, then it grew again | R6 |
| Restart | old processes ended, the count started again | R7 |
| Quit during a search | all processes ended | R7 |
| VU3 with limit 10 | exactly 10 schedules | R2 |
| O4V with a time of 3 seconds | the search ended after 3.0 s | R2 |
| one worker killed from outside | result marked as not complete | errors |
| missing file, broken JSON, 0 workers | message, nothing started | errors |
| after the searches | files in `results/` and `logs/` exist | R8 |
| Excel after VO1, VU3, O4V and VT2 | the files contain the found schedules, for VT2 with limit 3000 the first 1000 | R9 |
| Excel during a search, with nothing found, and with a file that cannot be written | message, nothing saved | errors |

The Excel files were opened in LibreOffice and in Microsoft Excel on Windows. The check in Excel was done with
version 3.3 and the table was displayed correctly.

According to these tests the program meets requirements R1 to R9.
The problems that remain are listed in the next chapter.

## 10. Versions and known problems

The project is versioned in Git, in the repository <https://github.com/minipekka0/medical_projekt>.

| Version | Date | Change |
|---|---|---|
| 1.0 | 14 December 2026 | first version |
| 2.0 | 14 December 2026 | simpler code |
| 3.0 | 22 December 2026 | written again, minimum of day shifts per week |
| 3.1 | 1 January 2027 | tests work from every folder, complete documentation |
| 3.2 | 1 January 2027 | export to Excel |
| 3.3 | 1 January 2027 | clearer Excel table with days in rows |
| 3.4 | 1 January 2027 | number of the schedule in the header of the Excel table |

Known problems and limits:

* Only the first 1000 schedules are saved and exported to Excel. The rest are counted.
* The check before the search notices only days with too few doctors. If the rules are impossible for another reason,
  the search can take very long, so it is better to set a time limit.
* Rules cannot be changed during a search. The file has to be edited and the search started again with Restart.
* A misspelled name of a rule is ignored without a message.
* Some wrong values, for example a number written as text (`"day_need": "1"`) or a pair with only one name, show the error
  only in the console. The search does not start, but the window does not say why.
* Two searches started in the same second get the same file name and the second result replaces the first one.

## 11. Licence and authorship

The program has the MIT licence (see [LICENSE](../LICENSE)), so anybody may use and change it if they keep the licence text.
The author is named at the top of this file, in every source file and in the scripts in `bin/`. The examples in `rules/` have
the same author, but JSON files cannot contain comments. The project has no `lib` folder because it contains no third-party
code. The diagrams in `doc/img/` were made for this project in Mermaid.

The program and this documentation were created with the help of an AI assistant (Claude).

The rules in the examples are simplified and do not replace real labour law.
