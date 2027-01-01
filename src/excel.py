# Author: Matouš Tůma
"""Saving schedules as an Excel file (.xlsx).

An .xlsx file is a ZIP archive with a few small XML files inside. The standard library can write both,
so the program needs no extra library and also works on a computer where nothing can be installed.
"""
import zipfile
from xml.sax.saxutils import escape

from rules import count_shifts

# Numbers of the cell styles. They are the positions of the <xf> items inside <cellXfs> in STYLES.
PLAIN = 0
TITLE = 1
GRID = 2
DAY_TITLE = 3
NIGHT_TITLE = 4
DAY = 5
NIGHT = 6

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
<fills count="6">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFFFE08A"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF2F4B7C"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFFFF6DC"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFDCE6F2"/></patternFill></fill>
</fills>
<borders count="2">
<border><left/><right/><top/><bottom/></border>
<border><left style="thin"/><right style="thin"/><top style="thin"/><bottom style="thin"/></border>
</borders>
<cellStyleXfs count="1"><xf/></cellStyleXfs>
<cellXfs count="7">
<xf/>
<xf fontId="1" borderId="1" applyFont="1" applyBorder="1"/>
<xf borderId="1" applyBorder="1"/>
<xf fontId="1" fillId="2" borderId="1" applyFont="1" applyFill="1" applyBorder="1"/>
<xf fontId="2" fillId="3" borderId="1" applyFont="1" applyFill="1" applyBorder="1"/>
<xf fillId="4" borderId="1" applyFill="1" applyBorder="1"/>
<xf fillId="5" borderId="1" applyFill="1" applyBorder="1"/>
</cellXfs>
</styleSheet>"""


def text_cell(text, style):
    """escape changes < > & in names, otherwise they would break the XML."""
    return f'<c s="{style}" t="inlineStr"><is><t>{escape(text)}</t></is></c>'


def row(cells):
    return "<row>" + cells + "</row>\n"


def schedule_rows(rules, schedule, number):
    """One schedule as a table: a row for every day, the names of the doctors are in the cells."""
    # The first row must fill all 3 columns: the table viewer in PyCharm shows only as many columns as it has.
    header = text_cell(f"Schedule {number}", TITLE)
    header += text_cell("Day shift", DAY_TITLE)
    header += text_cell("Night shift", NIGHT_TITLE)
    rows = row(header)
    for day in range(rules["days"]):
        cells = text_cell(f"{day + 1} {rules['day_names'][day]}", GRID)
        cells += text_cell(", ".join(schedule[2 * day]), DAY)
        cells += text_cell(", ".join(schedule[2 * day + 1]), NIGHT)
        rows += row(cells)

    totals = []
    for name in rules["doctor"]:
        totals.append(f"{name} {count_shifts(schedule, name)}")
    rows += row(text_cell("Shifts:", PLAIN) + text_cell(", ".join(totals), PLAIN))
    return rows + row("")                       # empty row before the next schedule


def save_excel(path, rules, schedules):
    """Save all schedules below each other on one sheet. schedules = list of (number, schedule)."""
    rows = ""
    for number, schedule in schedules:
        rows += schedule_rows(rules, schedule, number)
    # Column 1 is for the day, columns 2 and 3 are wider for the names.
    columns = '<cols><col min="1" max="1" width="15" customWidth="1"/>'
    columns += '<col min="2" max="3" width="34" customWidth="1"/></cols>'
    sheet = f"{XML}<worksheet {MAIN}>{columns}<sheetData>{rows}</sheetData></worksheet>"

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as file:
        file.writestr("[Content_Types].xml", CONTENT_TYPES)
        file.writestr("_rels/.rels", MAIN_LINKS)
        file.writestr("xl/workbook.xml", WORKBOOK)
        file.writestr("xl/_rels/workbook.xml.rels", WORKBOOK_LINKS)
        file.writestr("xl/styles.xml", STYLES)
        file.writestr("xl/worksheets/sheet1.xml", sheet)
