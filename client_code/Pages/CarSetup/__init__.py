from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import CarSetupTemplate
from ... import i18n, state


class CarSetup(CarSetupTemplate):
    """#car: getting Spoken Miles through the car's speakers, and a test of the car's own buttons, for a parked car.
    The page says plainly that there is no CarPlay or Android Auto app. Engine: theme/assets/sb-parked.js SB.keyTest."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.heading, 1)
        i18n.texts(self, "heading", "test_button")
        self._keys = None
        self.test_part.visible = False
        self.lights = {"play": self.k_play, "pause": self.k_pause, "next": self.k_next, "previous": self.k_prev}
        state.live(self.last)

    @handle("test_button", "click")
    def test_button_click(self, **event_args):
        if self._keys is not None:
            self._stop()
            return
        for el in self.lights.values():
            el.classes["on"] = False
        self.test_part.visible = True
        self.last.text = i18n.t("Listening. Press the buttons on your steering wheel or on the car's screen.")
        self.test_button.text = i18n.t("Stop the test")
        course = "es-en" if i18n.lang() == "es" else "en-es"
        self._keys = window.SB.keyTest({"src": window.SB_HERO[course]["src"], "title": i18n.t("Button test"),
                                        "onPress": anvil.js.report_exceptions(self._pressed)})

    def _pressed(self, name):
        if name == "failed":
            self.last.text = i18n.t("The sample didn't load. Check your connection and try again.")
            return
        self.lights[name].classes["on"] = True
        self.last.text = i18n.t("{button} works.").replace("{button}", {"play": i18n.t("Play"), "pause": i18n.t("Pause"), "next": i18n.t("Next"), "previous": i18n.t("Back")}[name])

    def _stop(self):
        if self._keys is not None:
            self._keys.destroy()
            self._keys = None
        self.test_button.text = i18n.t("Start the test")
        self.last.text = i18n.t("Test stopped. The buttons that lit up work with your lessons too.")

    def leave(self):
        if self._keys is not None:
            self._keys.destroy()
            self._keys = None
