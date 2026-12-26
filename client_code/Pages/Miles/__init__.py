from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import MilesTemplate
from ... import courses, i18n, state


def big(n):
    return "{:,}".format(int(n)) if i18n.lang() != "es" else "{:,}".format(int(n)).replace(",", ".")


class Miles(MilesTemplate):
    """#miles: minutes really listened, per language, and (only if the person types their usual trip) how far that is,
    marked as their estimate. No location. The share card is drawn in the browser and holds no name or place unless
    typed here (theme/assets/sb-parked.js SB.mileCard)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.heading, 1)
        i18n.texts(self, "heading", "save_button", "forget_button", "share_button", "with_dist")
        r: dict = state.call("mile_log") or {}
        self.rows: list = r.get("courses") or []
        self.trip: dict = r.get("trip") or {}
        self.pick = 0
        self.unit.items = [("km", "km"), ("miles", "mi")]
        state.set_control_attr(self.unit, "aria-label", i18n.t("Kilometres or miles"))
        state.set_control_attr(self.dist, "inputmode", "decimal")
        state.set_control_attr(self.mins, "inputmode", "numeric")
        state.set_control_attr(self.name_box, "maxlength", "40")
        if self.trip:
            self.dist.text, self.mins.text, self.unit.selected_value = self.trip["dist"], self.trip["minutes"], self.trip["unit"]
        self._draw()

    def _dist(self, minutes):
        return minutes * self.trip["dist"] / self.trip["minutes"] if self.trip else None

    def _dist_text(self, minutes):
        d = self._dist(minutes)
        if d is None:
            return ""
        unit = "km" if self.trip["unit"] == "km" else i18n.t("miles")
        return i18n.t("about {n} {unit}, going by your usual trip").replace("{n}", big(round(d))).replace("{unit}", unit)

    def _draw(self):
        total = sum(x["minutes"] for x in self.rows)
        self.none_part.visible = not self.rows
        self.log_part.visible = bool(self.rows)
        self.total.text = big(total)
        self.total_word.text = i18n.t("minute listened") if total == 1 else i18n.t("minutes listened")
        self.total_dist.text = self._dist_text(total)
        self.total_dist.visible = bool(self.trip)
        self.forget_button.visible = bool(self.trip)
        top = max([x["minutes"] for x in self.rows] + [1])
        self.lines.items = [dict(x, share=x["minutes"] / float(top), dist=self._dist_text(x["minutes"])) for x in self.rows]
        self.which.items = [(i18n.t("All languages"), -1)] * (len(self.rows) > 1) + [
            (self._lang(x), i) for i, x in enumerate(self.rows)]
        state.set_control_attr(self.which, "aria-label", i18n.t("Which language is on the card"))
        self._card()

    def _lang(self, x):
        return str(courses.TARGET_NAMES[i18n.lang()][x["target"]])

    def _card(self):
        if not self.rows:
            return
        i = self.which.selected_value
        i = -1 if i is None else int(i)
        one = self.rows[i] if i >= 0 else None
        minutes = one["minutes"] if one else sum(x["minutes"] for x in self.rows)
        lang = self._lang(one) if one else ""
        sub = (i18n.t("of speaking {lang} out loud, on the road").replace("{lang}", lang) if one else
               i18n.t("of speaking new languages out loud, on the road"))
        dist = self._dist_text(minutes) if self.trip and self.with_dist.checked else ""
        name = (self.name_box.text or "").strip()[:40]
        title = i18n.minutes(minutes, big(minutes))
        window.SB.mileCard(self.dom_nodes["card"], {"title": title, "sub": sub, "distance": dist, "name": name, "foot": "spokenmiles.com"})
        self.words = ". ".join([x for x in (name, title + " " + sub, dist) if x])
        self.dom_nodes["card"].setAttribute("aria-label", self.words)
        self.with_dist.visible = bool(self.trip)

    @handle("which", "change")
    @handle("with_dist", "change")
    @handle("name_box", "change")
    def card_change(self, **event_args):
        self._card()

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = state.call("set_trip", self.dist.text, self.mins.text, self.unit.selected_value)
        if r:
            self.trip = r["trip"] or {}
            self._draw()

    @handle("forget_button", "click")
    def forget_button_click(self, **event_args):
        r = state.call("set_trip", 0, 0, "km")
        if r:
            self.trip = {}
            self.dist.text = self.mins.text = ""
            self._draw()

    @handle("share_button", "click")
    def share_button_click(self, **event_args):
        how = window.SB.shareCanvas(self.dom_nodes["card"], "spoken-miles.png", self.words)
        if how == "saved":
            state.toast(i18n.t("The picture is in your downloads."), "ok")
