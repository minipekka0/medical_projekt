"""Run in the project folder: python -m unittest discover -s test -v"""
import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from rules import count_shifts, find_problems, load_rules
from scheduler import search, split_work, start_workers


def is_vt2_correct(schedule):
    """The VT2 rules written once more, without using the program."""
    names = [team[0] for team in schedule]
    for day, day_name in enumerate(["Mon", "Tue", "Wed", "Thu"]):
        day_doctor, night_doctor = names[2 * day], names[2 * day + 1]
        if day_doctor == night_doctor or day_doctor == "Cyril":
            return False
        if day_name in ("Mon", "Wed") and "Adam" in (day_doctor, night_doctor):
            return False
        if day > 0 and names[2 * day - 1] == day_doctor:
            return False
    return names.count("David") >= 2 and names.count("Eva") <= 3


class SchedulerTest(unittest.TestCase):
    def test_vo1_has_4_schedules(self):
        self.assertEqual(len(list(search(load_rules("rules/vo1.json"), []))), 4)

    def test_vt2_same_as_trying_everything(self):
        rules = load_rules("rules/vt2.json")
        rules["team_size"] = rules["team_size"][:8]         # only 4 days, 5^8 possibilities
        teams = [(name,) for name in rules["doctor"]]
        expected = [list(s) for s in itertools.product(teams, repeat=8) if is_vt2_correct(s)]
        self.assertEqual(sorted(search(rules, [])), sorted(expected))

    def test_tasks_give_every_schedule_once(self):
        rules = load_rules("rules/vt2.json")
        rules["team_size"] = rules["team_size"][:8]
        from_tasks = [schedule for task in split_work(rules, 50) for schedule in search(rules, task)]
        self.assertEqual(sorted(from_tasks), sorted(search(rules, [])))

    def test_o4v_hana_has_a_day_shift_every_week(self):
        schedule = next(search(load_rules("rules/o4v.json"), []))
        for week in range(4):
            day_shifts = schedule[14 * week:14 * week + 14:2]
            self.assertGreaterEqual(count_shifts(day_shifts, "Hana"), 1)

    def test_r5x_is_impossible(self):
        self.assertTrue(find_problems(load_rules("rules/r5x.json")))

    def test_4_workers_find_exactly_10(self):
        processes, shared = start_workers(load_rules("rules/vu3.json"), 4, 10, "test")
        results = [shared["results"].get(timeout=30) for _ in range(10)]
        for process in processes:
            process.join()
        self.assertEqual(shared["found"].value, 10)
        self.assertEqual(sorted(number for number, _ in results), list(range(1, 11)))


if __name__ == "__main__":
    unittest.main()
