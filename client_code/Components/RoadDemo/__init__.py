from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import RoadDemoTemplate
from ... import courses

LABELS = {
    "en": {"play": "Hear 90 seconds of lesson 1", "pause": "Pause", "again": "Hear it again", "listen": "You hear",
           "say": "Your turn: say it in Spanish", "repeat": "Say it after the voice", "answer": "Then you hear",
           "failed": "The sample didn't load. Check your connection and try again.", "prev": "Previous phrase", "next": "Next phrase",
           "driver": "Driver answers", "passenger": "Passenger answers", "both": "Say it together"},
    "es": {"play": "Escucha 90 segundos de la lección 1", "pause": "Pausa", "again": "Escúchalo otra vez",
           "listen": "Escuchas", "say": "Tu turno: dilo en inglés", "repeat": "Repítelo después de la voz",
           "answer": "Y después escuchas", "failed": "La muestra no cargó. Revisa tu conexión y vuelve a intentarlo.",
           "prev": "Frase anterior", "next": "Frase siguiente", "driver": "Responde quien maneja", "passenger": "Responde quien acompaña",
           "both": "Díganla juntos"},
}


class RoadDemo(RoadDemoTemplate):
    """The landing hero's live demo: 90 seconds of lesson 1 as a road in 3D you can drive and click. passenger=True plays
    it by passenger mode's rules (#together). The engine is mounted when the component is on screen (it measures the road)
    and stopped when the page closes, so the sample never keeps playing on another page."""

    def __init__(self, **properties):
        self._course, self._lang, self._rd, self._pass = "en-es", "en", None, False
        super().__init__(**properties)

    @property
    def course(self):
        return self._course

    @course.setter
    def course(self, value):
        self._course = value if value in courses.COURSES else "en-es"

    @property
    def lang(self):
        return self._lang

    @lang.setter
    def lang(self, value):
        self._lang = value if value in LABELS else "en"

    @property
    def passenger(self):
        return self._pass

    @passenger.setter
    def passenger(self, value):
        self._pass = bool(value)

    @handle("", "show")
    def form_show(self, **event_args):
        self.stop()
        if not window.get("SB") or not window.SB.get("road"):
            return  # the still frame in the template stays
        self._rd = window.SB.road(self.dom_nodes["mount"], {
            "course": self._course, "labels": self._labels(), "pass": self._pass, "voice": self._lang,
            "onEnd": anvil.js.report_exceptions(lambda: self.raise_event("ended"))})

    def _labels(self):
        """The labels, with "say it in <the course's language>"."""
        d = dict(LABELS[self._lang])
        target = str(courses.COURSES[self._course]["target"])
        name = str(courses.TARGET_NAMES[self._lang][target])
        d["say"] = ("Tu turno: dilo en %s" if self._lang == "es" else "Your turn: say it in %s") % name
        return d

    @handle("", "hide")
    def form_hide(self, **event_args):
        self.stop()

    def stop(self):
        if self._rd is not None:
            self._rd.destroy()
            self._rd = None

    def engine(self):
        """The running engine (tests call state() on it)."""
        return self._rd
