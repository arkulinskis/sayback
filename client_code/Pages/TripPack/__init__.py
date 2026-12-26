from anvil import *
import anvil.js

from ._anvil_designer import TripPackTemplate
from ... import courses, i18n, router, shop, state


class TripPack(TripPackTemplate):
    """#trip/<spanish|french|italian>: six 12-minute lessons for a trip that starts soon (server_code/TripPacks.py).
    It can only be bought once its lessons are imported, the audio is connected and an admin has switched it on;
    before that the page takes an email address, once."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        by_slug = {str(courses.COURSES[c]["slug"]): c for c in courses.FOR_LEARNER["en"]}
        want = args[0] if args else ""
        saved = state.store_get("sayback.course")
        self.course = by_slug.get(want) or (want if want in by_slug.values() else (saved if saved in by_slug.values() else "en-es"))
        state.heading(self.heading, 1)
        for code, el in (("en-es", self.sw_es), ("en-fr", self.sw_fr), ("en-it", self.sw_it)):
            el.classes["on"] = code == self.course
        d = state.call("trip_info", self.course)
        i18n.texts(self, "mine_line", "buy_button", "wait_button", "wait_done")
        self.d: dict = d or {"lessons": [], "open": False, "owned": False}
        lang = str(courses.TARGET_NAMES[i18n.lang()][courses.COURSES[self.course]["target"]])
        self.heading.text = i18n.t("Six lessons before you fly: {lang}").replace("{lang}", lang)
        self.sell_part.visible = self.d["open"] and not self.d["owned"]
        self.wait_part.visible = not self.d["open"] and not self.d["owned"]
        self.mine_line.visible = self.d["owned"]
        if self.d["open"]:
            self.price.text = shop.money(self.d, self.d["price"])
        self.lessons.items = [dict(x, course=self.course, owned=self.d["owned"], lang=courses.COURSES[self.course]["target"])
                              for x in self.d["lessons"]] or [{"n": i + 1, "title": t, "plan": True} for i, t in enumerate(PLAN)]
        me = state.me()
        self.email_box.text = (me or {}).get("email") or ""
        state.set_control_attr(self.email_box, "autocomplete", "email")
        state.set_control_attr(self.email_box, "aria-label", i18n.t("Your email"))

    @handle("buy_button", "click")
    def buy_button_click(self, **event_args):
        shop.buy(self.d["product"])

    @handle("wait_button", "click")
    def wait_button_click(self, **event_args):
        r = state.call("join_waitlist", self.email_box.text or "", "trip-" + self.course, "trip pack page")
        if r:
            self.wait_ask.visible = False
            self.wait_done.visible = True


PLAN = [{"en": "At the restaurant", "es": "En el restaurante"}, {"en": "At the hotel", "es": "En el hotel"},
        {"en": "Finding your way", "es": "Orientarte"}, {"en": "Trains, buses and taxis", "es": "Trenes, autobuses y taxis"},
        {"en": "In the shops", "es": "En las tiendas"}, {"en": "Asking for help", "es": "Pedir ayuda"}]
