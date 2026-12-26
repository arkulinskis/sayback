"""A gift that opens on a day the giver picks, with an optional voice message. Extends server_code/Gifts.py without
touching the gifts table: everything here lives in gift_extras (one row per gift code), read so that gifts sold before
this update, and gifts in an app whose owner hasn't accepted the new table yet, work exactly as they did.

Date: the giver's local day and time plus their time zone, turned into one instant by the browser. Before it, the link says
only that a gift is waiting and when it opens; gift_public and redeem_gift both refuse to show or open more.
No email is ever sent to the receiver: the giver sends the link.
Voice: up to 60 seconds, recorded on a click, at most 900 KB. Only someone with the gift code can fetch it (after the
opening date), the giver can delete it at any time, and it is deleted for good on voice_until: 90 days after the
opening date (or after the recording, when there is no date).
"""
import base64
import datetime as dt

import anvil
import anvil.server
from anvil.tables import app_tables

from . import common as C

MAX_BYTES = 900_000
MAX_SECONDS = 60
KEEP_DAYS = 90
TYPES = ("audio/mp4", "audio/webm", "audio/ogg", "audio/mpeg")


def row(code):
    """The extras of a gift, or None (also while the table isn't accepted yet). Drops a voice message past its end date."""
    try:
        r = app_tables.gift_extras.get(code=code)
    except Exception:
        return None
    if r is not None and r["voice"] is not None and r["voice_until"] is not None and r["voice_until"] < C.now():
        _drop_voice(r)
    return r


def _drop_voice(r):
    r.update(voice=None, voice_type=None, voice_seconds=None, voice_until=None, updated=C.now())


def sealed(code):
    r = row(code)
    return bool(r is not None and r["opens_at"] is not None and r["opens_at"] > C.now())


def extras(code):
    """What the giver's card and the receiver's page add to a gift dict."""
    r = row(code)
    if r is None:
        return {"opens_at": "", "opens_text": "", "tz": "", "sealed": False, "voice": False, "voice_seconds": 0, "voice_until": ""}
    return {"opens_at": C.iso(r["opens_at"]) if r["opens_at"] else "", "opens_text": r["opens_local"] or "", "tz": r["tz"] or "",
            "sealed": sealed(code), "voice": r["voice"] is not None, "voice_seconds": int(r["voice_seconds"] or 0),
            "voice_until": C.iso(r["voice_until"]) if r["voice_until"] else ""}


def _until(r):
    base = r["opens_at"] if r["opens_at"] is not None and r["opens_at"] > C.now() else C.now()
    return base + dt.timedelta(days=KEEP_DAYS)


def _my_gift(code):
    from . import Gifts
    me = C.require_user()
    g = app_tables.gifts.get(code=Gifts.clean(code))
    if g is None or g["buyer"] != me:
        return None, C.fail("That gift isn't in your account.")
    if g["redeemed_by"] is not None or g["refunded"]:
        return None, C.fail("This gift has already been opened or refunded, so its card can't change any more.")
    return g, None


def _ensure(code):
    r = app_tables.gift_extras.get(code=code)
    return r if r is not None else app_tables.gift_extras.add_row(code=code, created=C.now(), updated=C.now())


@anvil.server.callable(require_user=True)
def set_gift_date(code, opens_at, local, tz):
    """opens_at = the instant (ISO, UTC) or "" for "opens right away"; local = "2027-06-20 08:00" as the giver typed it."""
    g, problem = _my_gift(code)
    if problem or g is None:
        return problem
    if not opens_at:
        r = row(g["code"])
        if r is not None:
            r.update(opens_at=None, opens_local=None, tz=None, updated=C.now())
            if r["voice"] is not None:
                r["voice_until"] = _until(r)
        return C.ok(extras=extras(g["code"]))
    try:
        when = dt.datetime.fromisoformat(str(opens_at).replace("Z", "+00:00"))
    except ValueError:
        return C.fail("Pick a day and a time.")
    if when.tzinfo is None:
        return C.fail("Pick a day and a time.")
    if not C.now() < when < C.now() + dt.timedelta(days=400):
        return C.fail("Pick a moment between now and about a year from now.")
    r = _ensure(g["code"])
    r.update(opens_at=when, opens_local=C.text(local, 16), tz=C.text(tz, 60), updated=C.now())
    if r["voice"] is not None:
        r["voice_until"] = _until(r)
    return C.ok(extras=extras(g["code"]))


@anvil.server.callable(require_user=True)
def set_gift_voice(code, data, kind, seconds):
    """data = the recording as base64 text (the browser made it after a click on Record)."""
    g, problem = _my_gift(code)
    if problem or g is None:
        return problem
    if C.rate_limited("gift_voice", 20, 3600):
        return C.fail("That's a lot of recordings at once. Please try again in a while.")
    clean_up()
    kind = str(kind or "").split(";")[0].strip().lower()
    try:
        raw, seconds = base64.b64decode(str(data or ""), validate=True), float(seconds)
    except (ValueError, TypeError):
        return C.fail("The recording didn't arrive in one piece. Please try again.")
    if kind not in TYPES or not 500 < len(raw) <= MAX_BYTES or not 0 < seconds <= MAX_SECONDS + 2:
        return C.fail("A voice message can be up to 60 seconds long.")
    r = _ensure(g["code"])
    r.update(voice=anvil.BlobMedia(kind, raw, name="message"), voice_type=kind, voice_seconds=round(seconds, 1), updated=C.now())
    r["voice_until"] = _until(r)
    return C.ok(extras=extras(g["code"]))


@anvil.server.callable(require_user=True)
def delete_gift_voice(code):
    """The giver can take the message back at any time, also after the gift was opened."""
    from . import Gifts
    me = C.require_user()
    g = app_tables.gifts.get(code=Gifts.clean(code))
    if g is None or g["buyer"] != me:
        return C.fail("That gift isn't in your account.")
    r = row(g["code"])
    if r is not None:
        _drop_voice(r)
    return C.ok(extras=extras(g["code"]))


@anvil.server.callable
def gift_voice(code):
    """The message as base64, for whoever holds the gift link, once the gift may be opened (the giver: any time)."""
    from . import Gifts
    if C.rate_limited("gift_voice_play", 60, 3600):
        return C.fail("Too many tries. Please wait a little and try again.")
    g = app_tables.gifts.get(code=Gifts.clean(code))
    r = row(g["code"]) if g is not None else None
    if g is None or r is None or r["voice"] is None or g["refunded"]:
        return C.fail("There's no voice message on this gift.")
    if sealed(g["code"]) and g["buyer"] != C.me():
        return C.fail("This gift isn't open yet.")
    return C.ok(data=base64.b64encode(r["voice"].get_bytes()).decode("ascii"), kind=r["voice_type"])


def clean_up():
    """Deletes every voice message past its end date. Runs with each new recording and each admin look at the gifts, and
    row() does the same for one gift, so an expired message is never played."""
    n = 0
    try:
        for r in app_tables.gift_extras.search():
            if r["voice"] is not None and r["voice_until"] is not None and r["voice_until"] < C.now():
                _drop_voice(r)
                n += 1
    except Exception as e:
        print("gift voice clean-up skipped: %r" % e)
    return n
