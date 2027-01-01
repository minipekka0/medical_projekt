# Author: Matouš Tůma
"""Tests of the rules and of the search. Start them with bin/run_tests.bat or in PyCharm."""
import itertools
import os
import sys
import tempfile
import unittest
import zipfile
from xml.etree import ElementTree

# PyCharm starts the tests in the folder test/, but the paths "rules/..." start in the project folder.
PROJECT_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
os.chdir(PROJECT_FOLDER)

# Python must know where to look for the imports: the project folder is for "src.rules",
# the folder src/ is for "from rules import ..." inside scheduler.py.
sys.path.insert(0, PROJECT_FOLDER)
sys.path.insert(0, os.path.join(PROJECT_FOLDER, "src"))
from src.excel import save_excel
from src.rules import count_shifts, find_problems, load_rules
from src.scheduler import search, split_work, start_workers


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

    def test_excel_has_every_shift(self):
        rules = load_rules("rules/vo1.json")
        rules["doctor"] = {"Adam": {}, "B < C": {}}         # < must not break the file
        schedule = [("Adam",), ("B < C",), ("Adam",), ("Adam",)]
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "test.xlsx")
            save_excel(path, rules, [(1, schedule)])
            with zipfile.ZipFile(path) as file:
                sheet = ElementTree.fromstring(file.read("xl/worksheets/sheet1.xml"))
        rows = [["".join(cell.itertext()) for cell in line] for line in sheet.iter() if line.tag.endswith("}row")]
        self.assertEqual(rows[0], ["Schedule 1", "Day shift", "Night shift"])
        self.assertEqual(rows[1], ["1 Mon", "Adam", "B < C"])
        self.assertEqual(rows[2], ["2 Tue", "Adam", "Adam"])
        self.assertEqual(rows[3], ["Shifts:", "Adam 3, B < C 1"])


if __name__ == "__main__":
    unittest.main()
