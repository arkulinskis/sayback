from anvil import *
import anvil.js
import anvil.server
from anvil.js import window

from ._anvil_designer import GiftTemplate
from ... import courses, i18n, shop, state

VOICE_MAX = 60


class Gift(GiftTemplate):
    """#gift[/<course>]: the gift sales page (pick a language, then Level 1 / the complete course / every language as
    a gift) plus "Your gifts" for signed-in givers. #gift/card/<code>: the giver's card: name + message, print, copy
    the redeem link. Buying = shop.buy(product, gift=True); the webhook makes the code (server_code/Gifts.py)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        if len(args) > 1 and args[0] == "card":
            self.sell_part.visible = False
            self._card(args[1])
            return
        self.card_part.visible = False
        self.course = args[0] if args and args[0] in courses.COURSES else "en-it"
        for code, el in (("en-es", self.g_es), ("en-fr", self.g_fr), ("en-it", self.g_it), ("es-en", self.g_en)):
            el.classes["on"] = code == self.course
        s = shop.info(self.course) or {}
        offers = s.get("gifts") or []
        self.offers.items = [dict(p, currency=s.get("currency") or "$", course=self.course, best=p["kind"] == "complete",
                                  picked=False) for p in offers]
        if offers and not any(p["open"] for p in offers):
            self.closed_note.text = "Gift cards open with the shop, very soon. The buttons put you on the list for opening day."
            self.closed_note.visible = True
        self.mine_part.visible = False
        if state.me():
            r = state.call_quiet("my_gifts") or {}
            gifts = r.get("gifts") or []
            self.mine.items = gifts
            self.mine_part.visible = bool(gifts)

    # ---------------------------------------------------------------- one card
    def _card(self, code):
        self.code = code
        self.g = {}
        if not state.me():
            self.card_state.text = "Sign in to see this gift card."
            self.card_state.visible = True
            self.card.visible = self.edit_part.visible = self.more_part.visible = False
            return
        r: dict = {}
        try:
            r = anvil.server.call("gift_card", code)
        except anvil.server.AppOfflineError:
            r = {"ok": False, "error": "You're offline. Connect to see this gift card."}
        if not r.get("ok"):
            self.card_state.text = str(r.get("error") or "That gift isn't in your account.")
            self.card_state.visible = True
            self.card.visible = self.edit_part.visible = self.more_part.visible = False
            return
        self.g: dict = dict(r["gift"])
        state.heading(self.card_heading, 1)
        self._draw()
        self.to_box.text = self.g["to_name"]
        self.msg_box.text = self.g["message"]
        state.set_control_attr(self.to_box, "maxlength", "60")
        state.set_control_attr(self.msg_box, "maxlength", "280")
        if self.g["redeemed"] or self.g["refunded"]:
            self.card_state.text = ("Opened %s. It's in their library now." % (self.g.get("redeemed_at") or "")[:10]
                                    if self.g["redeemed"] else "This gift was refunded.")
            self.card_state.visible = True
            self.save_button.visible = False
        self._more()

    # ---------------------------------------------------------------- the day it opens, and a voice message
    def _more(self):
        g = self.g
        shut = g["redeemed"] or g["refunded"]
        self.more_part.visible = not shut or g["voice"]
        self.date_button.visible = self.quick_xmas.visible = self.quick_dad.visible = not shut
        self.quick_now.visible = bool(g["opens_at"]) and not shut
        self.rec_button.visible = not shut and bool(window.SB.rec.can())
        self.rec_button.text = "Record a new one" if g["voice"] else "Record"
        self.voice_delete.visible = g["voice"]
        self.rec_keep.visible = False
        self._new = ("", "", 0.0)
        if g["opens_at"]:
            self.date_line.text = "Opens %s (%s)." % (self._nice_date(g["opens_text"]), g["tz"] or "your time zone")
            self.dom_nodes["when"].value = g["opens_text"].replace(" ", "T")
        else:
            self.date_line.text = "No day set: it opens as soon as they have the link."
        self.rec_line.text = ("Your message is on the gift: %d seconds. Deleted for good on %s." % (g["voice_seconds"], state.short_date(g["voice_until"]))
                              if g["voice"] else ("" if window.SB.rec.can() else "This browser can't record sound. Open this page on your phone."))
        player = self.dom_nodes["player"]
        player.style.display = "none"
        if g["voice"]:
            r = state.call_quiet("gift_voice", g["code"])
            if r and r.get("ok"):
                player.src = window.SB.voice(r["data"], r["kind"])
                player.style.display = ""

    def _nice_date(self, local):
        day, time = (local + " ").split(" ")[:2]
        return "%s at %s" % (state.short_date(day), time)

    def _set_date(self, value):
        """value = "2027-06-20T08:00" in the giver's own time zone, or "" for right away."""
        iso = tz = ""
        if value:
            when = window.Date(value)
            if str(when) == "Invalid Date":
                state.toast("Pick a day and a time.", "error")
                return
            iso, tz = str(when.toISOString()), str(window.Intl.DateTimeFormat().resolvedOptions().timeZone or "")
        r = state.call("set_gift_date", self.code, iso, str(value).replace("T", " "), tz)
        if r:
            self.g.update(dict(r["extras"]))
            self._more()
            state.toast("The day is set." if value else "It opens right away.", "ok")

    @handle("date_button", "click")
    def date_button_click(self, **event_args):
        value = str(self.dom_nodes["when"].value or "")
        if not value:
            state.toast("Pick a day and a time.", "error")
            return
        self._set_date(value)

    @handle("quick_xmas", "click")
    def quick_xmas_click(self, **event_args):
        now = window.Date()
        year = int(now.getFullYear()) + (1 if int(now.getMonth()) == 11 and int(now.getDate()) >= 25 else 0)
        self.dom_nodes["when"].value = "%d-12-25T08:00" % year
        self._set_date("%d-12-25T08:00" % year)

    @handle("quick_dad", "click")
    def quick_dad_click(self, **event_args):
        """The third Sunday of June (Canada, the US, the UK, France and Latin America: other countries differ)."""
        year = int(window.Date().getFullYear())
        for y in (year, year + 1):
            first = int(window.Date(y, 5, 1).getDay())       # 0 = Sunday
            day = 1 + (7 - first) % 7 + 14
            if window.Date(y, 5, day, 8).getTime() > window.Date.now():
                value = "%d-06-%02dT08:00" % (y, day)
                self.dom_nodes["when"].value = value
                self._set_date(value)
                return

    @handle("quick_now", "click")
    def quick_now_click(self, **event_args):
        self.dom_nodes["when"].value = ""
        self._set_date("")

    @handle("rec_button", "click")
    def rec_button_click(self, **event_args):
        if window.SB.rec.on():
            window.SB.rec.stop()
            return
        self.rec_keep.visible = False
        self.dom_nodes["player"].style.display = "none"
        fire = anvil.js.report_exceptions
        window.SB.rec.start({"max": VOICE_MAX, "onTick": fire(self._rec_tick), "onDone": fire(self._rec_done), "onFail": fire(self._rec_fail)})
        self.rec_line.text = "Your browser asks to use the microphone. Nothing is saved until you press Put it on the gift."

    def _rec_tick(self, seconds):
        self.rec_button.text = "Stop"
        self.rec_line.text = "Recording: %d of %d seconds" % (int(seconds), VOICE_MAX)

    def _rec_done(self, data, kind, seconds, url):
        self.rec_button.text = "Record again"
        self._new = (str(data), str(kind), float(seconds))
        player = self.dom_nodes["player"]
        player.src = url
        player.style.display = ""
        self.rec_line.text = "Listen to it. It isn't on the gift yet."
        self.rec_keep.visible = True

    def _rec_fail(self, why):
        self.rec_button.text = "Record"
        self.rec_line.text = ("The microphone is blocked for this site. Allow it in your browser's settings, then try again."
                              if why == "denied" else "We couldn't record here. Try another browser or your phone.")

    @handle("rec_keep", "click")
    def rec_keep_click(self, **event_args):
        r = state.call("set_gift_voice", self.code, *self._new)
        if r:
            self.g.update(dict(r["extras"]))
            self._more()
            state.toast("Your voice is on the gift.", "ok")

    @handle("voice_delete", "click")
    def voice_delete_click(self, **event_args):
        if not confirm("It is deleted for good.", title="Delete your voice message?", buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            return
        r = state.call("delete_gift_voice", self.code)
        if r:
            self.g.update(dict(r["extras"]))
            self._more()

    def leave(self):
        if window.get("SB") and window.SB.get("rec"):
            window.SB.rec.cancel()

    def link(self):
        origin = str(window.location.origin)
        return "%s/#redeem/%s" % (origin, self.g["code"])

    def _draw(self):
        g = self.g
        self.gc_to.text = ("For " + g["to_name"]) if g["to_name"] else "For you"
        self.gc_what.text = g["label"] + ", yours for life"
        self.gc_msg.text = ("“%s”" % g["message"]) if g["message"] else ""
        self.gc_msg.visible = bool(g["message"])
        self.gc_link.text = self.link().replace("https://", "").replace("http://", "")
        self.gc_code.text = g["nice"]

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = state.call("set_gift_note", self.code, self.to_box.text or "", self.msg_box.text or "")
        if r:
            self.g = r["gift"]
            self._draw()
            state.toast("Card saved.", "ok")

    @handle("print_button", "click")
    def print_button_click(self, **event_args):
        window.print()

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        text = "%s\n%s" % (("A gift for you, " + self.g["to_name"] + ": ") if self.g["to_name"] else "A gift for you: ",
                           self.link())
        try:
            window.navigator.clipboard.writeText(text)
            state.toast("Link copied. Paste it into a text or an email.", "ok")
        except Exception:
            alert(self.link(), title="Copy this link")
