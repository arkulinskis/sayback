from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import ParkedTemplate
from ... import i18n, router, state


class Parked(ParkedTemplate):
    """#parked: about three minutes over the phrases saved (or asked for again) while driving, cut from the real lesson
    audio (server_code/Marks.py parked_review, theme/assets/sb-parked.js SB.clips). It opens only after "I'm parked":
    a promise from the person, no location is used. Here words can be added to a line that sounded wrong."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self._eng = None
        self.items: list = []
        self.i = 0
        state.heading(self.heading, 1)
        self.review_part.visible = self.empty_part.visible = self.report_part.visible = self.done_part.visible = self.reports_part.visible = False
        i18n.texts(self, "heading", "parked_button", "no_audio", "known_button", "keep_button", "again_button", "wrong_button", "report_send", "more_button")
        self.report_box.placeholder = i18n.t("The ending is cut off")
        n = (state.call_quiet("marks_count") or {}).get("count") or 0
        self.gate_text.text = (i18n.t("{n} phrases are waiting. This page asks you to read and tap, so it is only for a parked car.").replace("{n}", str(n))
                               if n else i18n.t("This page asks you to read and tap, so it is only for a parked car."))

    @handle("parked_button", "click")
    def parked_button_click(self, **event_args):
        self.gate_part.visible = False
        self._load()
        if self.items and self._eng is not None:
            self._eng.play()

    def _load(self):
        r = state.call("parked_review", None)
        if not r:
            self.gate_part.visible = True
            return
        self.items = r["items"]
        self.reports.items = r["reports"]
        self.reports_part.visible = bool(r["reports"])
        self.empty_part.visible = not self.items
        self.review_part.visible = bool(self.items)
        if not self.items:
            return
        mins = max(2, int(round(r["seconds"] / 60.0)))
        self.sum_line.text = i18n.t("{n} phrases, about {m} minutes").replace("{n}", str(len(self.items))).replace("{m}", str(mins))
        if r["more"]:
            self.sum_line.text += ". " + i18n.t("{n} more wait for next time.").replace("{n}", str(r["more"]))
        self.no_audio.visible = not self.items[0]["url"]
        self._stop()
        self._eng = window.SB.clips(self.dom_nodes["stage"], {
            "items": self.items, "labels": {"play": i18n.t("Play"), "pause": i18n.t("Pause"), "listen": i18n.t("Listen"), "turn": i18n.t("Your turn: say it out loud"),
                                             "answer": i18n.t("The answer"), "failed": i18n.t("This phrase's audio didn't load.")},
            "onShow": anvil.js.report_exceptions(self._show)})

    def _show(self, i):
        self.i = int(i)
        it = self.items[self.i]
        kind = i18n.t("You saved it") if it["kind"] == "saved" else i18n.t("You asked for it again")
        if it["times"] > 1:
            kind += " · " + i18n.t("{n} times").replace("{n}", str(it["times"]))
        self.from_line.text = "%s · %s %s" % (kind, it["code"], i18n.pick(it["lesson"]))
        self.report_part.visible = False
        self.report_box.text = it["note"]
        self.known_button.enabled = self.keep_button.enabled = True

    def _go(self, i):
        if self._eng is not None:
            self._eng.go(i, True)

    def _hush(self):
        if self._eng is not None:
            self._eng.pause()

    def _end(self):
        self.review_part.visible = False
        self.done_part.visible = True

    def _next(self):
        if self.i + 1 < len(self.items):
            self._go(self.i + 1)
        else:
            self._hush()
            self._end()

    @handle("known_button", "click")
    def known_button_click(self, **event_args):
        r = state.call_quiet("mark_known", self.items[self.i]["id"], True)
        if not r or not r.get("ok"):
            state.toast(i18n.t("That didn't save. Check your connection and try again."), "error")
            return
        self._next()

    @handle("keep_button", "click")
    def keep_button_click(self, **event_args):
        self._next()

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        self._go(self.i)

    @handle("wrong_button", "click")
    def wrong_button_click(self, **event_args):
        self._hush()
        self.report_part.visible = True
        state.focus(self.report_box)

    @handle("report_send", "click")
    def report_send_click(self, **event_args):
        it = self.items[self.i]
        r = state.call("report_line", it["id"], self.report_box.text or "")
        if r:
            it["note"], it["report"] = r["mark"]["note"], r["mark"]["report"]
            self.report_part.visible = False
            state.toast(i18n.t("Thank you. We'll listen to that line and you'll see the answer here."), "ok")

    @handle("more_button", "click")
    def more_button_click(self, **event_args):
        self.done_part.visible = False
        self._load()

    def _stop(self):
        if self._eng is not None:
            self._eng.destroy()
            self._eng = None

    def leave(self):
        self._stop()
