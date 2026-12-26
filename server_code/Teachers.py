"""Who checked the lessons. Nobody had when this was written, so the pages show nothing until an admin fills in a real
person who really read or heard that level and agreed to be named (Admin > Teachers). Never shown before all of that.
Table teachers: course, level (0 = the trip pack), name, about, checked_on, agreed, shown.
"""
import datetime as dt

import anvil.server
from anvil.tables import app_tables

from . import common as C
from . import Catalog
from . import courses as K


def shown(course, level=None):
    """[{level, name, about, checked_on}] for a course (or one level of it); empty until someone is filled in."""
    try:
        rows = [r for r in app_tables.teachers.search(course=course) if r["shown"] and r["agreed"] and r["name"]]
    except Exception:
        return []        # the table isn't accepted yet
    if level is not None:
        rows = [r for r in rows if r["level"] == level]
    return [{"level": int(r["level"]), "name": r["name"], "about": r["about"] or "", "checked_on": C.iso(r["checked_on"])}
            for r in sorted(rows, key=lambda r: (r["level"], r["name"]))]


def _row(r):
    return {"id": r.get_id(), "course": r["course"], "course_name": K.COURSES.get(r["course"], {}).get("name", r["course"]), "level": int(r["level"]),
            "name": r["name"] or "", "about": r["about"] or "", "checked_on": C.iso(r["checked_on"]) if r["checked_on"] else "", "shown": bool(r["shown"])}


@anvil.server.callable(require_user=True)
def admin_teachers():
    C.require_admin()
    return {"teachers": [_row(r) for r in sorted(app_tables.teachers.search(), key=lambda r: (r["course"], r["level"]))]}


@anvil.server.callable(require_user=True)
def admin_teacher_add(course, level, name, about, checked_on, agreed):
    C.require_admin()
    name, about = C.text(name, 60), C.text(about, 160)
    if not Catalog.course_ok(course) or level not in (0, 1, 2, 3, 4, 5):
        return C.fail("Pick the course and the level they checked.")
    if len(name) < 2:
        return C.fail("Type the teacher's name as they want it shown.")
    try:
        day = dt.date.fromisoformat(str(checked_on or "")[:10])
    except ValueError:
        return C.fail("When did they finish checking it? Pick the date.")
    if day > C.now().date() + dt.timedelta(days=1):
        return C.fail("That date is in the future: add them once the check is done.")
    if agreed is not True:
        return C.fail("Tick the box: they checked every line of this level and agreed to be named.")
    r = app_tables.teachers.add_row(course=course, level=level, name=name, about=about or None, checked_on=day, agreed=True, shown=True, created=C.now())
    return C.ok(teacher=_row(r))


@anvil.server.callable(require_user=True)
def admin_teacher_remove(row_id):
    C.require_admin()
    r = C.row_by_id(app_tables.teachers, row_id)
    if r is not None:
        r.delete()
    return C.ok()
