from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import PlayerTemplate
from ... import i18n, prefs


class Player(PlayerTemplate):
    """The lesson player around theme/assets/sb-player.js. The page calls load(...) with a signed audio link;
    the engine reports listening through the tick event (position, listened seconds, done) for save_progress.
    trip (minutes, 0 = whole lesson) stops at the pep talk that fits and raises stopped(part = the part that's next);
    think (0/2/4 extra seconds) holds the audio after each prompt (cues from get_lesson); failed(wanted_to_play) lets
    the page fetch a fresh link and swap() it in at the same second. It stops (and saves) when the page closes."""

    def __init__(self, **properties):
        self._pl = None
        super().__init__(**properties)

    def load(self, src, start=0, title="", album="", marks=None, labels=None, trip=0, think=0, cues="",
             line="", seconds=2700):
        """line = the lesson's phrase timeline (get_lesson). Speed, passenger mode and the car buttons come from prefs."""
        self.stop()
        fire = anvil.js.report_exceptions
        self._pl = window.SB.player(self.dom_nodes["mount"], {
            "src": src, "start": start or 0, "title": title, "album": album, "marks": marks or [],
            "labels": labels or {}, "trip": trip or 0, "think": think or 0, "cues": cues or "",
            "line": line or "", "seconds": seconds or 2700, "rate": prefs.speed(), "pass": prefs.passenger(),
            "wheel": prefs.wheel(), "lang": i18n.lang(),
            "onTick": fire(lambda pos, heard, done: self.raise_event("tick", position=pos, listened=heard, done=bool(done))),
            "onEnd": fire(lambda left=0: self.raise_event("ended", left=float(left or 0))),
            "onMark": fire(lambda second, kind: self.raise_event("marked", second=float(second), kind=str(kind))),
            "onRate": fire(lambda x: prefs.save("speed", float(x))),
            "onError": fire(lambda want=False: self.raise_event("failed", wanted=bool(want))),
            "onStop": fire(lambda part: self.raise_event("stopped", part=int(part))),
            "onNext": fire(lambda: self.raise_event("next"))})

    def swap(self, src, at, play=False):
        """A fresh signed link for the same lesson, at the same second (and playing again if it was)."""
        if self._pl is not None:
            self._pl.swap(src, at, bool(play))

    def set_trip(self, minutes):
        if self._pl is not None:
            self._pl.trip(minutes)

    def set_think(self, seconds):
        if self._pl is not None:
            self._pl.think(seconds)

    def set_pref(self, key, value):
        """A choice made in Components/TripSetup, applied to the lesson that is loaded."""
        if self._pl is None:
            return
        if key == "trip":
            self._pl.trip(value)
        elif key == "think":
            self._pl.think(value)
        elif key == "speed":
            self._pl.speed(value)
        elif key == "pass":
            self._pl.passenger(bool(value))
        elif key == "wheel":
            self._pl.wheel(value)

    def in_car(self):
        return bool(self._pl.state()["car"]) if self._pl is not None else False

    def position(self):
        return float(self._pl.state()["position"] or 0) if self._pl is not None else 0.0

    def is_playing(self):
        return bool(self._pl.state()["playing"]) if self._pl is not None else False

    def play(self):
        if self._pl is not None:
            self._pl.play()

    def car(self, on=True):
        if self._pl is not None:
            self._pl.car(on)

    def engine(self):
        return self._pl

    def stop(self):
        if self._pl is not None:
            self._pl.destroy()
            self._pl = None

    @handle("", "hide")
    def form_hide(self, **event_args):
        self.stop()
