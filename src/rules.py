# Author: Matouš Tůma
"""Loading the hospital rules from a JSON file and checking one shift against them.

A schedule is a list of teams, one team (tuple of names) per shift, ordered in time:
[Mon day, Mon night, Tue day, Tue night, ...]. So shift number s is on day s // 2
and it is a night shift when s % 2 == 1.
"""
import json

WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def load_rules(path):
    with open(path, encoding="utf-8") as file:
        rules = json.load(file)
    shift_count = 2 * rules["days"]

    first = WEEK.index(rules.get("start_day", "Mon"))
    rules["day_names"] = []
    for day in range(rules["days"]):
        rules["day_names"].append(WEEK[(first + day) % 7])

    rules["team_size"] = []
    for shift in range(shift_count):
        rules["team_size"].append(team_size(rules, shift))

    rules["doctor"] = {}                        # name -> doctor, to find a doctor quickly
    for doctor in rules["doctors"]:
        doctor["shifts_off"] = []
        for text in doctor.get("off", []):
            doctor["shifts_off"].extend(parse_shifts(rules, text))
        rules["doctor"][doctor["name"]] = doctor

    rules["available"] = []
    for shift in range(shift_count):
        rules["available"].append(available_doctors(rules, shift))

    rules["forbidden_pairs"] = []               # each item: first name, second name, forbidden shifts
    for pair in rules.get("never_together", []):
        when = "all"
        if len(pair) == 3:
            when = pair[2]
        rules["forbidden_pairs"].append([pair[0], pair[1], parse_shifts(rules, when)])
    return rules


def is_night(shift):
    return shift % 2 == 1


def team_size(rules, shift):
    """How many doctors the shift needs."""
    if is_night(shift):
        key = "night_need"
    else:
        key = "day_need"
    if rules["day_names"][shift // 2] in ("Sat", "Sun"):
        weekend_key = "weekend_" + key
        if weekend_key in rules:
            return rules[weekend_key]
    return rules[key]


def parse_shifts(rules, text):
    """Turn "Mon", "weekend", "weekday", "all", "5" or "8-14" (+ " day" / " night") into shift numbers."""
    words = text.split(" ")
    want_day = True
    want_night = True
    if len(words) == 2 and words[1] == "day":
        want_night = False
    elif len(words) == 2 and words[1] == "night":
        want_day = False
    elif len(words) != 1:
        raise ValueError(f"unknown time: {text}")

    shifts = []
    for day in parse_days(rules, words[0]):
        if want_day:
            shifts.append(2 * day)
        if want_night:
            shifts.append(2 * day + 1)
    return shifts


def parse_days(rules, text):
    """Turn "Mon", "weekend", "weekday", "all", "5" or "8-14" into day numbers."""
    if text == "all":
        names = WEEK
    elif text == "weekday":
        names = ["Mon", "Tue", "Wed", "Thu", "Fri"]
    elif text == "weekend":
        names = ["Sat", "Sun"]
    elif text in WEEK:
        names = [text]
    else:                                       # "5" or "8-14"
        numbers = text.split("-")
        first = int(numbers[0])
        last = int(numbers[-1])                 # [-1] = the last item, for "5" it is the same number
        return range(first - 1, last)           # people count days from 1, the program from 0

    days = []
    for day in range(rules["days"]):
        if rules["day_names"][day] in names:
            days.append(day)
    return days


def available_doctors(rules, shift):
    """Names of doctors who can work the shift. Those who prefer this kind of shift come first."""
    if is_night(shift):
        kind = "night"
    else:
        kind = "day"
    prefer = []
    others = []
    for doctor in rules["doctors"]:
        if shift in doctor["shifts_off"]:
            continue
        if doctor.get("prefers") == kind:
            prefer.append(doctor["name"])
        else:
            others.append(doctor["name"])
    return prefer + others


def find_problems(rules):
    """Quick check before the search: days when there are not enough doctors."""
    problems = []
    for day in range(rules["days"]):
        day_shift = 2 * day
        night_shift = 2 * day + 1
        day_doctors = rules["available"][day_shift]
        night_doctors = rules["available"][night_shift]
        day_need = rules["team_size"][day_shift]
        night_need = rules["team_size"][night_shift]
        title = f"Day {day + 1} ({rules['day_names'][day]})"

        if len(day_doctors) < day_need:
            problems.append(f"{title}, day shift: {day_need} doctors needed, only {len(day_doctors)} available.")
        if len(night_doctors) < night_need:
            problems.append(f"{title}, night shift: {night_need} doctors needed, only {len(night_doctors)} available.")

        free = len(day_doctors)                 # doctors who can work at least one of the two shifts
        for name in night_doctors:
            if name not in day_doctors:
                free += 1
        need = day_need + night_need
        if free < need and not rules.get("allow_24_hours", False):
            problems.append(f"{title}: {need} doctors needed for both shifts, only {free} available.")
    return problems


def is_team_allowed(rules, schedule, team):
    """Can the team work the next shift after `schedule`?"""
    if not has_skills(rules, team):
        return False
    if not can_work_together(rules, team, len(schedule)):
        return False
    for name in team:
        if not is_doctor_allowed(rules, schedule, name):
            return False
    return are_minimums_met(rules, schedule + [team])


def has_skills(rules, team):
    """Are there enough doctors with every needed skill?"""
    skill_need = rules.get("skill_need", {})
    for skill in skill_need:
        skilled = 0
        for name in team:
            doctor = rules["doctor"][name]
            if "skills" in doctor and skill in doctor["skills"]:
                skilled += 1
        if skilled < skill_need[skill]:
            return False
    return True


def can_work_together(rules, team, shift):
    """Check the rules never_together and only_with."""
    for first, second, shifts in rules["forbidden_pairs"]:
        if first in team and second in team and shift in shifts:
            return False
    only_with = rules.get("only_with", {})
    for name in only_with:
        if name in team:
            has_partner = False
            for partner in only_with[name]:
                if partner in team:
                    has_partner = True
            if not has_partner:
                return False
    return True


def is_doctor_allowed(rules, schedule, name):
    """Personal limits of one doctor who should work the next shift."""
    doctor = rules["doctor"][name]
    shift = len(schedule)
    if shift > 0 and name in schedule[shift - 1]:       # worked the previous shift = no rest
        if is_night(shift) and not rules.get("allow_24_hours", False):
            return False
        if not is_night(shift) and rules.get("no_day_after_night", False):
            return False
    if "max_shifts" in doctor and count_shifts(schedule, name) >= doctor["max_shifts"]:
        return False
    if "max_nights_in_row" in doctor and is_night(shift):
        if nights_in_row(schedule, name) >= doctor["max_nights_in_row"]:
            return False
    if "max_days_in_row" in doctor:
        if days_in_row(schedule, name) >= doctor["max_days_in_row"]:
            return False
    return True


def nights_in_row(schedule, name):
    """How many nights in a row the doctor worked just before the next shift, which is a night."""
    count = 0
    night = len(schedule) - 2                   # the previous night is 2 shifts back
    while night >= 0 and name in schedule[night]:
        count += 1
        night -= 2
    return count


def days_in_row(schedule, name):
    """How many days in a row (day or night shift) the doctor worked before the day of the next shift."""
    count = 0
    day = len(schedule) // 2 - 1                # yesterday
    while day >= 0 and (name in schedule[2 * day] or name in schedule[2 * day + 1]):
        count += 1
        day -= 1
    return count


def count_shifts(schedule, name):
    count = 0
    for team in schedule:
        if name in team:
            count += 1
    return count


def are_minimums_met(rules, schedule):
    """Minimums can be checked only at the end: of a week, or of the whole schedule."""
    if len(schedule) % 14 == 13:                # 7 days = 14 shifts, the last day shift of a week was just filled
        week_start = len(schedule) - 13
        day_shifts = []
        for shift in range(week_start, len(schedule), 2):       # step 2 = only day shifts
            day_shifts.append(schedule[shift])
        for doctor in rules["doctors"]:
            if count_shifts(day_shifts, doctor["name"]) < doctor.get("min_day_shifts_per_week", 0):
                return False
    if len(schedule) == len(rules["team_size"]):
        for doctor in rules["doctors"]:
            if count_shifts(schedule, doctor["name"]) < doctor.get("min_shifts", 0):
                return False
    return True


def schedule_to_text(rules, schedule, number):
    """The schedule as a table for doctors."""
    # :<30 = add spaces up to 30 characters, so the columns are aligned
    text = f"Schedule {number}\n"
    text += f"{'Day':<8}{'Day shift':<30}Night shift\n"
    for day in range(rules["days"]):
        day_team = ", ".join(schedule[2 * day])
        night_team = ", ".join(schedule[2 * day + 1])
        text += f"{day + 1:>2} {rules['day_names'][day]:<5}{day_team:<30}{night_team}\n"
    totals = []
    for name in rules["doctor"]:
        totals.append(f"{name} {count_shifts(schedule, name)}")
    text += "Number of shifts: " + ", ".join(totals) + "\n"
    return text
