# Author: Matouš Tůma
"""Searching for schedules in several processes at once."""
import itertools
import multiprocessing
import os
import time

from rules import is_team_allowed

MAX_SAVED = 1000            # there can be millions of schedules: all are counted, only the first ones are saved
TASKS_PER_WORKER = 20


def write_log(name, text):
    """Add one line to logs/<name>.log. fsync writes it to the disk now, so it survives a computer crash."""
    os.makedirs("logs", exist_ok=True)
    with open(f"logs/{name}.log", "a", encoding="utf-8") as file:
        file.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} process {os.getpid()}: {text}\n")
        file.flush()
        os.fsync(file.fileno())


def allowed_teams(rules, schedule):
    """All teams that can work the next shift."""
    shift = len(schedule)
    allowed = []
    for team in itertools.combinations(rules["available"][shift], rules["team_size"][shift]):
        if is_team_allowed(rules, schedule, team):
            allowed.append(team)
    return allowed


def search(rules, schedule, running=None):
    """Backtracking: yield every complete schedule that starts with `schedule`.

    yield works like yield return in C#: it gives one schedule and then the search continues.
    """
    if running is not None:
        running.wait()              # Pause: the process sleeps here until Resume
    if len(schedule) == len(rules["team_size"]):
        yield schedule
        return
    for team in allowed_teams(rules, schedule):
        for complete in search(rules, schedule + [team], running):
            yield complete


def split_work(rules, count):
    """Fill the first shifts in all allowed ways until there are at least `count` beginnings.

    Every beginning is one task. They are all different, so no schedule is found twice.
    """
    tasks = [[]]
    for shift in range(len(rules["team_size"])):
        if len(tasks) >= count:
            break
        longer_tasks = []
        for task in tasks:
            for team in allowed_teams(rules, task):
                longer_tasks.append(task + [team])
        tasks = longer_tasks
    return tasks


def worker(number, rules, limit, run_name, shared):
    """Code of one process: take a task, search it, repeat until there are no tasks."""
    log_name = f"{run_name}_worker{number + 1}"
    write_log(log_name, "started")
    while True:
        task = shared["tasks"].get()
        if task is None:            # None = no more tasks
            break
        write_log(log_name, f"searching schedules that start with {task}")
        for schedule in search(rules, task, shared["running"]):
            # The lock lets only one process at a time change the counter,
            # so every schedule gets its own number and the limit is exact.
            with shared["found"].get_lock():
                if limit > 0 and shared["found"].value >= limit:
                    write_log(log_name, "limit reached")
                    return
                shared["found"].value += 1
                schedule_number = shared["found"].value
            shared["found_by"][number] += 1
            if schedule_number <= MAX_SAVED:
                shared["results"].put((schedule_number, schedule))
        shared["tasks_done"][number] += 1
        write_log(log_name, f"task done, found {shared['found_by'][number]} schedules so far")
    write_log(log_name, "finished, no more tasks")


def start_workers(rules, worker_count, limit, run_name):
    """Prepare the tasks and the shared objects and start the processes. limit 0 = no limit."""
    tasks = split_work(rules, worker_count * TASKS_PER_WORKER)
    shared = {
        "tasks": multiprocessing.Queue(),
        "results": multiprocessing.Queue(),
        "running": multiprocessing.Event(),                         # set = search, not set = pause
        "found": multiprocessing.Value("q", 0),                     # "q" = 64-bit number, there can be billions
        "found_by": multiprocessing.Array("q", worker_count),       # for Status, each worker writes only its place
        "tasks_done": multiprocessing.Array("i", worker_count),
        "task_count": len(tasks),
    }
    shared["running"].set()
    for task in tasks:
        shared["tasks"].put(task)
    for number in range(worker_count):
        shared["tasks"].put(None)           # one "no more tasks" for every worker
    processes = []
    for number in range(worker_count):
        process = multiprocessing.Process(target=worker, args=(number, rules, limit, run_name, shared),
                                          name=f"Worker {number + 1}", daemon=True)
        process.start()
        processes.append(process)
    return processes, shared
