from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import TripSetupTemplate
from ... import i18n, prefs, state


class TripSetup(TripSetupTemplate):
    """"I have 22 minutes": everything to set before driving, with big buttons. full=False shows only the minutes (the
    library), full=True also time to answer, speed, who is in the car and what the car's buttons do (the lesson page).
    Every choice is saved in the browser (client_code/prefs.py) and raised as changed(key, value).
    The microphone button appears only when the browser can prove that it understands speech on the device itself."""

    def __init__(self, **properties):
        self._full = True
        super().__init__(**properties)
        self.mic.visible = False
        box = self.dom_nodes["minutes"]
        box.addEventListener("change", anvil.js.report_exceptions(self._typed))
        self._can_talk()
        self.show()

    @property
    def full(self):
        return self._full

    @full.setter
    def full(self, value):
        self._full = bool(value)
        self.more.visible = self._full

    def _can_talk(self):
        sb = window.get("SB")
        if sb and sb.get("minutes"):
            try:
                self.mic.visible = bool(sb.minutes.can(i18n.lang()))
            except Exception:
                self.mic.visible = False

    def show(self, old=False, length=45):
        """old = a lesson saved on this phone before phrase timings existed: it can only stop at a pep talk."""
        trip, think, speed = prefs.trip(), prefs.think(), prefs.speed()
        self.dom_nodes["minutes"].value = str(trip) if trip else ""
        self.dom_nodes["minutes"].placeholder = str(length)
        for v, el in ((15, self.t_15), (30, self.t_30), (0, self.t_0)):
            self._on(el, v == trip)
        for v, el in ((-2, self.k_less), (0, self.k_0), (2, self.k_2), (4, self.k_4), (6, self.k_6)):
            self._on(el, v == think)
        self.speed_label.text = "%s×" % (("%.2f" % speed).rstrip("0").rstrip("."))
        two = prefs.passenger()
        self._on(self.p_one, not two)
        self._on(self.p_two, two)
        for v, el in (("phrase", self.w_phrase), ("ten", self.w_ten), ("lesson", self.w_lesson)):
            self._on(el, prefs.wheel() == v)
        if old:
            self.hint.text = i18n.t("This lesson was saved on your phone before exact trips existed, so it stops at a pep talk. Save it again on the Offline page to stop where you want.")
        elif trip:
            self.hint.text = i18n.t("Stops between two phrases after about {n} minutes and keeps your place. If the lesson ends sooner, the next one starts.").replace("{n}", str(trip))
        else:
            self.hint.text = i18n.t("Plays the whole lesson.")

    def _on(self, el, flag):
        el.classes["on"] = flag
        state.set_attr(el, "aria-pressed", "true" if flag else "false")

    def _set(self, key, value):
        prefs.save(key, value)
        self.show()
        self.raise_event("changed", key=key, value=value)

    def _minutes(self, n):
        n = int(n or 0)
        self._set("trip", max(prefs.TRIP_MIN, min(prefs.TRIP_MAX, n)) if n > 0 else 0)

    def _typed(self, event):
        try:
            self._minutes(float(event.target.value or 0))
        except (TypeError, ValueError):
            self.show()

    def step_click(self, event):
        now = prefs.trip() or 45
        self._minutes(now + int(event.currentTarget.getAttribute("data-step")))

    def trip_click(self, event):
        self._minutes(int(event.currentTarget.getAttribute("data-trip") or 0))

    def think_click(self, event):
        self._set("think", int(event.currentTarget.getAttribute("data-think") or 0))

    def speed_click(self, event):
        self._set("speed", prefs.next_speed(int(event.currentTarget.getAttribute("data-step"))))

    def pass_click(self, event):
        self._set("pass", event.currentTarget.getAttribute("data-pass") == "2")

    def wheel_click(self, event):
        self._set("wheel", event.currentTarget.getAttribute("data-wheel"))

    def mic_click(self, event):
        self.mic.classes["on"] = True
        n = window.SB.minutes.listen(i18n.lang())
        self.mic.classes["on"] = False
        if n:
            self._minutes(n)
        else:
            state.toast(i18n.t("We didn't catch a number. Type it instead."), "error")
