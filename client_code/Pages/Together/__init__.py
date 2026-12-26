from anvil import *

from ._anvil_designer import TogetherTemplate
from ... import i18n, prefs, router, state


class Together(TogetherTemplate):
    """#together: what passenger mode is, tried on the free sample (RoadDemo with passenger=True), and a way to start
    lesson 1 with it switched on."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.heading, 1)
        i18n.texts(self, "heading", "start_button")
        es = i18n.lang() == "es"
        self.road.lang = "es" if es else "en"
        self.road.course = "es-en" if es else (state.store_get("sayback.course") or "en-es")

    @handle("start_button", "click")
    def start_button_click(self, **event_args):
        prefs.save("pass", True)
        course = state.store_get("sayback.course") or ("es-en" if i18n.lang() == "es" else "en-es")
        if not state.me():
            router.remember_after(router.href("lesson", course, "L1-01"))
            router.go("auth", "signup")
            return
        router.go("home", course)
        state.toast(i18n.t("Passenger mode is on. Pick a lesson and press play."), "ok")
