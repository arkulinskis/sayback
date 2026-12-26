"""Phrases to come back to, the parked review, "something's wrong with this line", and the mile log.

While driving there is one big button (and the car's own "previous" button): the player sends only WHERE it was pressed.
save_marks() finds the phrase in the lesson's timeline. Later, once the person says they are parked, parked_review()
gives a short playlist cut from the real lesson audio: the phrases they saved or asked to hear again, about three minutes.
Words about a wrong line are typed then, never while driving, and no voice is recorded.

Table marks: user, course, code, num (phrase number, see Timeline), second, kind ("saved" / "again"), times, status
("new", "known"), note, report ("", "open", "fixed", "checked"), created, updated, is_demo.
Table drive_prefs: user, data {"dist", "minutes", "unit"} = the person's own usual trip, typed by them. No location is used.
"""
import anvil.server
from anvil.tables import app_tables

from . import common as C
from . import Audio, Catalog, Timeline
from . import courses as K

REVIEW_SECONDS = 180
MAX_OPEN = 300
KINDS = ("saved", "again")
REPORTS = {"open": "We have it", "fixed": "Fixed", "checked": "Checked: it's right"}


def _mine(me):
    return app_tables.marks.search(user=me)


@anvil.server.callable(require_user=True)
def save_marks(items):
    """items = [{course, code, t, kind}] (up to 60: a drive without signal sends them all at once afterwards)."""
    me = C.require_user()
    if not isinstance(items, list):
        return C.fail("That didn't work.")
    have = {(r["course"], Catalog.is_pack(r["code"]), int(r["num"])): r for r in _mine(me)}
    timelines: dict = {}
    saved = 0
    for it in items[:60]:
        try:
            course, code, t, kind = str(it["course"]), str(it["code"]), float(it["t"]), str(it["kind"])
        except (KeyError, TypeError, ValueError):
            continue
        if kind not in KINDS or not Catalog.can_play(me, course, code) or not 0 <= t <= Catalog.seconds(course, code):
            continue
        if (course, code) not in timelines:
            timelines[(course, code)] = Timeline.phrases(course, code)
        rows = timelines[(course, code)]
        p = Timeline.at(rows, t)
        if p is None:
            continue
        key = (course, Catalog.is_pack(code), p["num"])
        r = have.get(key)
        if r is None:
            if len(have) >= MAX_OPEN:
                break
            have[key] = app_tables.marks.add_row(user=me, course=course, code=code, num=p["num"], second=p["t"], kind=kind, times=1,
                                                 status="new", note=None, report="", created=C.now(), updated=C.now(), is_demo=False)
        else:
            r.update(code=code, second=p["t"], kind="saved" if "saved" in (kind, r["kind"]) else "again", times=(r["times"] or 0) + 1,
                     status="new", updated=C.now())
        saved += 1
    return C.ok(saved=saved)


def _dict(r):
    w = Timeline.words(r["course"], r["code"], int(r["num"])) or ["", "", ""]
    ls = Catalog.lesson(r["course"], r["code"])
    return {"id": r.get_id(), "course": r["course"], "code": r["code"], "prompt": w[0], "answer": w[1], "speaker": w[2],
            "kind": r["kind"], "times": int(r["times"] or 1), "status": r["status"], "report": r["report"] or "", "note": r["note"] or "",
            "lesson": ls["title"] if ls else {"en": r["code"], "es": r["code"]}, "lang": K.COURSES[r["course"]]["target"]}


@anvil.server.callable(require_user=True)
def marks_count():
    me = C.require_user()
    try:
        return {"count": len([1 for r in _mine(me) if r["status"] == "new"])}
    except Exception:
        return {"count": 0}      # the table isn't accepted yet: the library simply shows no review


@anvil.server.callable(require_user=True)
def parked_review(course=None):
    """The playlist: [{id, prompt, answer, url, from, to, code ...}], saved phrases first, then the ones heard again most,
    at most three minutes. Grouped by lesson at the end, so the browser opens each lesson's audio once."""
    me = C.require_user()
    rows = [r for r in _mine(me) if r["status"] == "new" and (not course or r["course"] == course)
            and Catalog.can_play(me, r["course"], r["code"])]
    rows.sort(key=lambda r: (r["kind"] != "saved", -(r["times"] or 1), r["updated"]))
    items, total, left_out = [], 0.0, 0
    timelines: dict = {}
    for r in rows:
        key = (r["course"], r["code"])
        if key not in timelines:
            timelines[key] = Timeline.phrases(*key)
        same = [p for p in timelines[key] if p["num"] == int(r["num"])]
        if not same:
            continue
        asks = [p for p in same if not p["new"]] or same           # a recall: English, time to answer, answer
        p = min(asks, key=lambda x: abs(x["t"] - (r["second"] or 0)))
        length = p["end"] - p["t"] + 1.2
        if total + length > REVIEW_SECONDS and items:
            left_out += 1
            continue
        total += length
        ls = Catalog.lesson(*key)
        items.append(dict(_dict(r), **{"from": round(max(0, p["t"] - 0.25), 2), "to": round(p["end"] + 0.45, 2),
                                       "turn": round(p["t"] + p["p"], 2), "reveal": round(p["end"] - p["a"], 2), "url": Audio.url_for(ls["file"])}))
    first = {}
    for i, it in enumerate(items):
        first.setdefault((it["course"], it["code"]), i)
    items.sort(key=lambda it: first[(it["course"], it["code"])])
    return C.ok(items=items, seconds=int(total), more=left_out, audio=Audio.status() != "none",
                reports=[_dict(r) for r in sorted(_mine(me), key=lambda r: r["updated"], reverse=True) if r["report"]][:20])


@anvil.server.callable(require_user=True)
def mark_known(mark_id, known=True):
    me = C.require_user()
    r = C.row_by_id(app_tables.marks, mark_id)
    if r is None or r["user"] != me:
        return C.fail("That phrase isn't on your list any more.")
    r.update(status="known" if known else "new", updated=C.now())
    return C.ok()


@anvil.server.callable(require_user=True)
def report_line(mark_id, words):
    """"Something's wrong with this line": the second in the lesson is known already, these are the words."""
    me = C.require_user()
    words = C.text(words, 400)
    if len(words) < 3:
        return C.fail("Tell us in a few words what sounded wrong.")
    if C.rate_limited("report_line", 20, 3600):
        return C.fail("That's a lot of reports at once. Please try again in a while.")
    r = C.row_by_id(app_tables.marks, mark_id)
    if r is None or r["user"] != me:
        return C.fail("That phrase isn't on your list any more.")
    r.update(note=words, report="open", updated=C.now())
    return C.ok(mark=_dict(r))


# ------------------------------------------------------------------------------------------------ admin
@anvil.server.callable(require_user=True)
def admin_reports():
    C.require_admin()
    out = []
    for r in sorted(app_tables.marks.search(), key=lambda r: r["updated"], reverse=True):
        if r["report"]:
            s = int(r["second"] or 0)
            out.append(dict(_dict(r), at="%d:%02d" % (s // 60, s % 60), email=r["user"]["email"] if r["user"] is not None else ""))
    return {"reports": out[:300]}


@anvil.server.callable(require_user=True)
def admin_report_status(mark_id, status):
    C.require_admin()
    r = C.row_by_id(app_tables.marks, mark_id)
    if r is None or status not in REPORTS:
        return C.fail("That report no longer exists.")
    r["report"] = status
    return C.ok()


# ------------------------------------------------------------------------------------------------ the mile log
def _trip(me):
    try:
        r = app_tables.drive_prefs.get(user=me)
        d = r["data"] if r is not None else None
        return d if isinstance(d, dict) and d.get("dist") and d.get("minutes") else None
    except Exception:
        return None


@anvil.server.callable(require_user=True)
def mile_log():
    """Minutes really listened per language (from the player), and the person's own usual trip to turn them into distance."""
    me = C.require_user()
    secs: dict = {}
    for r in app_tables.listening.search(user=me):
        secs[r["course"]] = secs.get(r["course"], 0) + (r["seconds"] or 0)
    return C.ok(trip=_trip(me), courses=[{"course": c, "lang": K.COURSES[c]["lang"], "target": K.COURSES[c]["target"], "learner": K.COURSES[c]["learner"],
                                          "minutes": int(secs[c] // 60)} for c in Catalog.COURSES if secs.get(c, 0) >= 60])


@anvil.server.callable(require_user=True)
def set_trip(dist, minutes, unit):
    """The usual trip, as typed: 18 km in 25 minutes. dist = 0 forgets it."""
    me = C.require_user()
    try:
        dist, minutes = round(float(dist or 0), 1), int(float(minutes or 0))
    except (TypeError, ValueError):
        return C.fail("Use numbers: how far, and how many minutes.")
    r = app_tables.drive_prefs.get(user=me)
    if not dist:
        if r is not None:
            r.delete()
        return C.ok(trip=None)
    if unit not in ("km", "mi") or not 0.5 <= dist <= 1000 or not 2 <= minutes <= 900:
        return C.fail("Use numbers: how far, and how many minutes.")
    if dist / minutes * 60 > 130 * (1 if unit == "km" else 0.621):
        return C.fail("That's faster than a normal drive. Check the distance and the minutes.")
    data = {"dist": dist, "minutes": minutes, "unit": unit}
    if r is None:
        app_tables.drive_prefs.add_row(user=me, data=data, updated=C.now(), is_demo=False)
    else:
        r.update(data=data, updated=C.now())
    return C.ok(trip=data)
