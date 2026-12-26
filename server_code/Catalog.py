"""The courses, their 150 lessons each, and who may hear what.

Courses (client_code/courses.py): en-es / en-fr / en-it = Spoken Miles Spanish / French / Italian (English speakers),
es-en = Spoken Miles Inglés (Spanish speakers learn English). Lesson codes: L<level>-<nn>, e.g. L1-01. The data comes from lessons_data.py (tools/make_catalog.py).

Access: the first FREE lessons of Level 1 are free for anyone with an account (default: lesson 1); a level is open
when a purchase that isn't refunded covers it; admins hear everything.
"""
from anvil.tables import app_tables

from . import common as C
from . import lessons_data
from . import courses as K

_ALL = lessons_data.DATA["courses"]
COURSES = tuple(c for c in K.ORDER if c in _ALL)     # only courses whose lessons are built
LEVELS = (1, 2, 3, 4, 5)
_DATA = lessons_data.DATA
_INDEX = {c: {ls["code"]: ls for ls in _DATA["courses"][c]["lessons"]} for c in COURSES}


def course_ok(course):
    return course in COURSES


def course_name(course):
    return _DATA["courses"][course]["name"]


def is_pack(code):
    """T-01 ... T-06 = a trip pack lesson (TripPacks.py), not one of the 150."""
    return str(code or "").startswith("T-")


def seconds(course, code):
    """How long a lesson is: 45 minutes, a trip pack lesson 12."""
    ls = lesson(course, code)
    return float((ls or {}).get("seconds") or 2700)


def level_name(level, lang="en"):
    if not level:
        return {"en": "Trip pack", "es": "Paquete de viaje"}[lang]
    return _DATA["levels"][str(level)][lang]


def lessons(course):
    return _DATA["courses"][course]["lessons"]


def lesson(course, code):
    if is_pack(code):
        from . import TripPacks
        return TripPacks.lesson(course, code)
    return _INDEX.get(course, {}).get(code)


def neighbours(course, code):
    """(previous code, next code) in course order, None at either end."""
    if is_pack(code):
        from . import TripPacks
        codes = [ls["code"] for ls in TripPacks.lessons(course)]
    else:
        codes = [ls["code"] for ls in lessons(course)]
    if code not in codes:
        return None, None
    i = codes.index(code)
    return (codes[i - 1] if i > 0 else None), (codes[i + 1] if i + 1 < len(codes) else None)


def free_count():
    n = C.get_setting("free_lessons", 1)
    return n if isinstance(n, int) and 0 <= n <= 30 else 1


def is_free(code):
    return code in ["L1-%02d" % i for i in range(1, free_count() + 1)]


def live_purchases(user, course=None):
    if user is None:
        return []
    rows = app_tables.purchases.search(user=user)
    return [p for p in rows if not p["refunded"] and (course is None or p["course"] == course)]


def owned_levels(user, course):
    out = set()
    for p in live_purchases(user, course):
        out.update(int(x) for x in (p["levels"] or []) if int(x) in LEVELS)
    return out


def can_play(user, course, code):
    ls = lesson(course, code)
    if ls is None or user is None:
        return False
    if C.is_admin(user) or is_free(code):
        return True
    if is_pack(code):
        from . import TripPacks
        return TripPacks.owned(user, course)
    return ls["level"] in owned_levels(user, course)


def why_locked(user, course, code):
    """'' when it plays, else 'signin' / 'level1' ... 'level5' (the level the person would need)."""
    if user is None:
        return "signin"
    if can_play(user, course, code):
        return ""
    if is_pack(code):
        return "trip"
    ls = lesson(course, code)
    return "level%d" % (ls["level"] if ls else 1)
