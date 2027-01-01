# Author: Matouš Tůma
"""Saving schedules as an Excel file (.xlsx).

An .xlsx file is a ZIP archive with a few small XML files inside. The standard library can write both,
so the program needs no extra library and also works on a computer where nothing can be installed.
"""
import zipfile
from xml.sax.saxutils import escape

# Numbers of the cell styles. They are the positions of the <xf> items inside <cellXfs> in STYLES.
PLAIN = 0
BOLD = 1
GRID = 2
DAY = 3
NIGHT = 4
BOTH = 5

XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
MAIN = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE = "http://schemas.openxmlformats.org/package/2006"
SHEET_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml"

# The type of every file in the archive.
CONTENT_TYPES = f"""{XML}<Types xmlns="{PACKAGE}/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Override PartName="/xl/workbook.xml" ContentType="{SHEET_TYPE}.sheet.main+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="{SHEET_TYPE}.worksheet+xml"/>
<Override PartName="/xl/styles.xml" ContentType="{SHEET_TYPE}.styles+xml"/>
</Types>"""

# Where Excel finds the workbook, and where the workbook finds its sheet and styles.
MAIN_LINKS = f"""{XML}<Relationships xmlns="{PACKAGE}/relationships">
<Relationship Id="rId1" Type="{OFFICE}/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""

WORKBOOK_LINKS = f"""{XML}<Relationships xmlns="{PACKAGE}/relationships">
<Relationship Id="rId1" Type="{OFFICE}/worksheet" Target="worksheets/sheet1.xml"/>
<Relationship Id="rId2" Type="{OFFICE}/styles" Target="styles.xml"/>
</Relationships>"""

WORKBOOK = f"""{XML}<workbook {MAIN} xmlns:r="{OFFICE}">
<sheets><sheet name="Schedules" sheetId="1" r:id="rId1"/></sheets>
</workbook>"""

# Fonts, colours and borders. Excel requires the first two fills to be "none" and "gray125".
STYLES = f"""{XML}<styleSheet {MAIN}>
<fonts count="3">
<font><sz val="11"/><name val="Calibri"/></font>
<font><b/><sz val="11"/><name val="Calibri"/></font>
<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
</fonts>
<fills count="5">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFFFE08A"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF2F4B7C"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFC0392B"/></patternFill></fill>
</fills>
<borders count="2">
<border><left/><right/><top/><bottom/></border>
<border><left style="thin"/><right style="thin"/><top style="thin"/><bottom style="thin"/></border>
</borders>
<cellStyleXfs count="1"><xf/></cellStyleXfs>
<cellXfs count="6">
<xf/>
<xf fontId="1" applyFont="1"/>
<xf borderId="1" applyBorder="1"/>
<xf fontId="1" fillId="2" borderId="1" applyFont="1" applyFill="1" applyBorder="1"/>
<xf fontId="2" fillId="3" borderId="1" applyFont="1" applyFill="1" applyBorder="1"/>
<xf fontId="2" fillId="4" borderId="1" applyFont="1" applyFill="1" applyBorder="1"/>
</cellXfs>
</styleSheet>"""


def text_cell(text, style):
    """escape changes < > & in names, otherwise they would break the XML."""
    return f'<c s="{style}" t="inlineStr"><is><t>{escape(text)}</t></is></c>'


def number_cell(number, style):
    return f'<c s="{style}"><v>{number}</v></c>'


def row(cells):
    return "<row>" + cells + "</row>\n"


def doctor_row(name, schedule):
    """One doctor: D or N for every day and the number of shifts at the end."""
    cells = text_cell(name, GRID)
    day_shifts = 0
    night_shifts = 0
    for day in range(len(schedule) // 2):
        works_day = name in schedule[2 * day]
        works_night = name in schedule[2 * day + 1]
        if works_day:
            day_shifts += 1
        if works_night:
            night_shifts += 1

        if works_day and works_night:           # possible only with the rule allow_24_hours
            cells += text_cell("D+N", BOTH)
        elif works_day:
            cells += text_cell("D", DAY)
        elif works_night:
            cells += text_cell("N", NIGHT)
        else:
            cells += text_cell("", GRID)
    cells += number_cell(day_shifts, GRID)
    cells += number_cell(night_shifts, GRID)
    cells += number_cell(day_shifts + night_shifts, GRID)
    return row(cells)


def schedule_rows(rules, schedule, number):
    """One schedule as a table: a row for every doctor, a column for every day."""
    header = text_cell("Doctor", BOLD)
    for day in range(rules["days"]):
        header += text_cell(f"{day + 1} {rules['day_names'][day]}", BOLD)
    header += text_cell("Days", BOLD) + text_cell("Nights", BOLD) + text_cell("Total", BOLD)

    rows = row(text_cell(f"Schedule {number}", BOLD)) + row(header)
    for name in rules["doctor"]:
        rows += doctor_row(name, schedule)
    return rows + row("")                       # empty row before the next schedule


def save_excel(path, rules, schedules):
    """Save all schedules below each other on one sheet. schedules = list of (number, schedule)."""
    rows = row(text_cell("D = day shift, N = night shift", PLAIN)) + row("")
    for number, schedule in schedules:
        rows += schedule_rows(rules, schedule, number)
    columns = '<cols><col min="1" max="1" width="14" customWidth="1"/></cols>'      # wider column for names
    sheet = f"{XML}<worksheet {MAIN}>{columns}<sheetData>{rows}</sheetData></worksheet>"

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as file:
        file.writestr("[Content_Types].xml", CONTENT_TYPES)
        file.writestr("_rels/.rels", MAIN_LINKS)
        file.writestr("xl/workbook.xml", WORKBOOK)
        file.writestr("xl/_rels/workbook.xml.rels", WORKBOOK_LINKS)
        file.writestr("xl/styles.xml", STYLES)
        file.writestr("xl/worksheets/sheet1.xml", sheet)
