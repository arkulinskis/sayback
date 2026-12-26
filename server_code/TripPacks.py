"""The trip pack: six 12-minute lessons (restaurant, hotel, finding your way, transport, shops, help) for a trip that
starts soon, in Spanish, French and Italian. One payment per language (product <short>trip in client_code/courses.py).

The phrases are paid content and this repo is public, so nothing of them is in the code: an admin imports
sayback/trip-pack/trip-pack.json (Admin > Trip pack) into the table pack_lessons, and the MP3s go to the private bucket
as trip/<course>/T-01.mp3. A language can be sold only when its six lessons are imported, lesson audio is connected AND
an admin has switched it on (setting "trip_on"), so nobody can pay for something that can't be delivered.
Codes are T-01 ... T-06; Catalog.lesson / can_play / neighbours hand those to this module.
"""
import json

import anvil.server
from anvil.tables import app_tables

from . import common as C
from . import courses as K

PACK = "trip"
CODES = ["T-%02d" % n for n in range(1, 7)]
COURSES = [c for c in K.ORDER if K.COURSES[c]["learner"] == "en"]
SECONDS = 720


def _rows(course):
    try:
        return {r["code"]: r["data"] for r in app_tables.pack_lessons.search(pack=PACK, course=course)}
    except Exception:
        return {}      # the table arrives with an update the owner still has to accept: no pack yet, nothing else changes


def lesson(course, code):
    d = _rows(course).get(code) if course in COURSES and code in CODES else None
    if not d:
        return None
    name = "Spoken Miles trip pack %s %s.mp3" % (K.COURSES[course]["lang"], code)
    return {"code": code, "level": 0, "n": d["n"], "title": d["title"], "situation": d["situation"], "emotion": {}, "culture": "",
            "grammar": "", "file": "trip/%s/%s.mp3" % (course, code), "download": name, "marks": d["marks"], "mb": d["mb"],
            "pairs": d["pairs"], "seconds": d["seconds"], "tl": d["tl"]}


def lessons(course):
    rows = _rows(course)
    return [ls for ls in (lesson(course, c) for c in CODES if c in rows) if ls]


def product(course):
    return K.product_for(course, PACK)


def switched_on():
    v = C.get_setting("trip_on", [])
    return [c for c in v if c in COURSES] if isinstance(v, list) else []


def complete(course):
    return sorted(_rows(course)) == CODES


def on_sale(course):
    from . import Audio
    return course in switched_on() and Audio.status() != "none" and complete(course)


def owned(user, course):
    if user is None or course not in COURSES:
        return False
    return any(p["product"] == product(course) and not p["refunded"] for p in app_tables.purchases.search(user=user, course=course))


@anvil.server.callable
def trip_info(course):
    """The trip pack page: titles, one phrase of each lesson, whether it can be bought, and this person's progress."""
    if course not in COURSES:
        return C.fail("There's no such course.")
    from . import Shop
    me = C.me()
    s = Shop.settings()
    mine = owned(me, course) or C.is_admin(me)
    prog = {r["code"]: r for r in app_tables.progress.search(user=me, course=course)} if me is not None else {}
    out = []
    for ls in lessons(course):
        r = prog.get(ls["code"])
        out.append({"code": ls["code"], "n": ls["n"], "title": ls["title"], "situation": ls["situation"], "minutes": int(ls["seconds"] // 60),
                    "taste": ls["pairs"][0], "phrases": len(ls["pairs"]), "done": bool(r is not None and r["done"]),
                    "position": int((r["position"] or 0) if r is not None else 0)})
    return C.ok(course=course, lang=K.COURSES[course]["lang"], lessons=out, open=on_sale(course), owned=mine, product=product(course),
                price=s["prices"][PACK], currency=s["currency"], signed_in=me is not None)


# ------------------------------------------------------------------------------------------------ admin
def _clean(d):
    """One lesson from the import file, checked, or None."""
    try:
        n, course, code = int(d["n"]), str(d["course"]), str(d["code"])
        marks, tl = [float(x) for x in d["marks"]], str(d["tl"])
        pairs = [[C.text(p[0], 200), C.text(p[1], 200), C.text(p[2], 1)] for p in d["pairs"]]
        seconds, mb = float(d["seconds"]), float(d["mb"])
        title = {k: C.text(d["title"].get(k) or d["title"]["en"], 80) for k in ("en", "es")}
        situation = {k: C.text(d["situation"].get(k) or d["situation"]["en"], 200) for k in ("en", "es")}
    except (KeyError, TypeError, ValueError, IndexError, AttributeError):
        return None
    if course not in COURSES or code != "T-%02d" % n or code not in CODES or len(marks) != 4 or not pairs or len(tl) % 10 or not tl.isalnum():
        return None
    if not 60 <= seconds <= 2700 or len(tl) > 6000:
        return None
    return course, code, {"n": n, "title": title, "situation": situation, "marks": marks, "pairs": pairs, "seconds": seconds, "mb": mb, "tl": tl}


def _status():
    from . import Audio
    on = switched_on()
    return {"audio": Audio.status(), "courses": [{"course": c, "lang": K.COURSES[c]["lang"], "count": len(_rows(c)), "need": len(CODES),
                                                  "on": c in on, "selling": on_sale(c)} for c in COURSES]}


@anvil.server.callable(require_user=True)
def admin_trip():
    C.require_admin()
    return _status()


@anvil.server.callable(require_user=True)
def admin_trip_import(file):
    """The private trip-pack.json. Lessons already there are updated in place, so what people own keeps working."""
    C.require_admin()
    try:
        raw = file.get_bytes() if hasattr(file, "get_bytes") else str(file).encode("utf-8")
        data = json.loads(raw.decode("utf-8"))
        found = [_clean(x) for x in data["lessons"]] if data.get("kind") == "spoken-miles-trip-pack" else []
    except (ValueError, KeyError, TypeError, AttributeError):
        return C.fail("That isn't a trip-pack.json file.")
    good = [x for x in found if x]
    if not good or len(good) != len(found):
        return C.fail("That file has a lesson we can't read, so nothing was changed.")
    for course, code, d in good:
        r = app_tables.pack_lessons.get(pack=PACK, course=course, code=code)
        if r is None:
            app_tables.pack_lessons.add_row(pack=PACK, course=course, code=code, data=d, updated=C.now())
        else:
            r.update(data=d, updated=C.now())
    return C.ok(count=len(good), **_status())


@anvil.server.callable(require_user=True)
def admin_trip_test(course):
    """A playable link to the pack's first lesson: hear it before switching it on."""
    C.require_admin()
    from . import Audio
    ls = lesson(course, "T-01")
    return C.ok(url=Audio.url_for(ls["file"]) if ls else None)


@anvil.server.callable(require_user=True)
def admin_trip_switch(course, flag):
    C.require_admin()
    if course not in COURSES:
        return C.fail("There's no such course.")
    from . import Audio
    if flag and not (complete(course) and Audio.status() != "none"):
        return C.fail("Import the six lessons and connect the lesson audio first.")
    on = [c for c in switched_on() if c != course] + ([course] if flag else [])
    C.set_setting("trip_on", on)
    return C.ok(**_status())
