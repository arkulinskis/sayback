from anvil import *
from anvil.js import window

from ._anvil_designer import TripAdminRowTemplate
from ... import state


class TripAdminRow(TripAdminRowTemplate):
    """One language of the trip pack in Admin -> Trip pack. item = {course, lang, count, need, on, selling, audio}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self.name.text = it["lang"]
        self.status.text = "%d of %d lessons imported · audio %s" % (it["count"], it["need"], "connected" if it["audio"] != "none" else "not connected")
        self.badge.text = "On sale" if it["selling"] else "Off"
        self.try_button.enabled = it["count"] > 0 and it["audio"] != "none"
        self.switch_button.text = "Switch off" if it["on"] else "Switch on"

    @handle("try_button", "click")
    def try_button_click(self, **event_args):
        r = state.call("admin_trip_test", self.item["course"])
        if r and r["url"]:
            window.open(r["url"], "_blank", "noopener")

    @handle("switch_button", "click")
    def switch_button_click(self, **event_args):
        if state.call("admin_trip_switch", self.item["course"], not self.item["on"]):
            self.parent.raise_event("x-changed")
