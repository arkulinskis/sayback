"""When each phrase of a lesson starts (tools/make_timelines.py -> timeline_<course>.py; trip packs carry their own).

text(course, code) -> the string the player reads: 10 base-36 characters per phrase, or "" when there is none.
phrases(...) -> the same as a list: {i, t, p, a, num, new, end} in seconds. of_number(num) -> (lesson index, place).
Recorded gap in a recall = THINK seconds + the answer's length (sayback/tools/sayback.py). A new phrase is
prompt, answer, time to repeat it, answer again.
"""
import base64
import importlib
import zlib

from . import Catalog

THINK, NEW_LEAD, REPEAT_PAD, GAP = 3.0, 0.6, 1.5, 1.3


def text(course, code):
    if Catalog.is_pack(code):
        ls = Catalog.lesson(course, code)
        return (ls.get("tl") or "") if ls else ""
    if not Catalog.course_ok(course):
        return ""
    mod = importlib.import_module("." + "timeline_" + course.replace("-", "_"), __package__)
    packed = mod.DATA.get(code)
    return zlib.decompress(base64.b85decode(packed)).decode("ascii") if packed else ""


def phrases(course, code):
    s, out = text(course, code), []
    for i in range(0, len(s) - 9, 10):
        t, p, a, num = int(s[i:i + 3], 36) / 10.0, int(s[i + 3:i + 5], 36) / 10.0, int(s[i + 5:i + 7], 36) / 10.0, int(s[i + 7:i + 10], 36)
        new = num >= 6000
        end = t + p + (NEW_LEAD + a + a + REPEAT_PAD + a if new else THINK + a + a)
        out.append({"i": len(out), "t": t, "p": p, "a": a, "num": num % 6000, "new": new, "end": end})
    return out


def at(rows, second):
    """The phrase being practised at a second of the lesson (the first one before any has started)."""
    hit = rows[0] if rows else None
    for r in rows:
        if r["t"] > second + 0.3:
            break
        hit = r
    return hit


def words(course, code, num):
    """[prompt, answer, speaker] of a phrase number. In a lesson it can be a review from an earlier lesson."""
    if Catalog.is_pack(code):
        ls = Catalog.lesson(course, code)
        pairs = ls["pairs"] if ls else []
        return pairs[num] if num < len(pairs) else None
    lessons = Catalog.lessons(course)
    i, k = divmod(num, 40)
    if i >= len(lessons) or k >= len(lessons[i]["pairs"]):
        return None
    return lessons[i]["pairs"][k]
