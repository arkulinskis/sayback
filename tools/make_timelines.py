"""Build server_code/timeline_<course>.py: when every phrase of every lesson starts, from the lesson plans.

    python tools/make_timelines.py            (all four courses; needs Documents/CLAUDE/sayback/plans)

Run it after tools/make_catalog.py whenever a lesson was planned and rendered again. Only timings and phrase numbers are
written, no text. One phrase = 10 base-36 characters: start (3, deciseconds), prompt length (2, deciseconds), answer
length (2, deciseconds), number (3). number = lesson index (0-149) * 40 + the phrase's place in that lesson's "pairs",
plus 6000 when the phrase is new here (it is then heard twice, with time to repeat it).
Each lesson is stored zlib + base85, and a course's module is imported only when one of its lessons opens
(server_code/Timeline.py reads them).
"""
import base64
import json
import pathlib
import sys
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAYBACK = ROOT.parent / "sayback"
if not (SAYBACK / "plans").exists():         # a git worktree lives one folder deeper
    SAYBACK = ROOT.parent.parent / "sayback"
sys.path.insert(0, str(SAYBACK / "tools"))
import sayback as SB  # noqa: E402

DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"


def b36(n, width):
    out = ""
    while n:
        n, r = divmod(n, 36)
        out = DIGITS[r] + out
    assert len(out) <= width
    return out.rjust(width, "0")


def main():
    for course in SB.COURSES:
        lessons = SB.all_lessons(course)
        number = {s["id"]: i * 40 + k for i, ls in enumerate(lessons) for k, s in enumerate(ls["sentences"])}
        data, count = {}, 0
        for ls in lessons:
            code = SB.lesson_key(ls)
            events = json.loads((SAYBACK / "plans" / course / (code + ".json")).read_text(encoding="utf-8"))["events"]
            text = "".join(b36(round(e["t"] * 10), 3) + b36(round(e["pd"] * 10), 2) + b36(round(e["ad"] * 10), 2) +
                           b36(number[e["sid"]] + (6000 if e["kind"] == "new" else 0), 3)
                           for e in events if e["kind"] != "narr")
            count += len(text) // 10
            data[code] = base64.b85encode(zlib.compress(text.encode("ascii"), 9)).decode("ascii")
        out = ROOT / "server_code" / ("timeline_%s.py" % course.replace("-", "_"))
        out.write_bytes(('"""Made by tools/make_timelines.py (timings only). Don\'t edit by hand."""\nimport json\n\nDATA = json.loads(%r)\n'
                         % json.dumps(data, separators=(",", ":"))).encode("utf-8"))
        print(course, len(data), "lessons,", count, "phrases,", out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
