from anvil import *
import anvil.js

from ._anvil_designer import ChooseTemplate
from ... import i18n, state

# The Promo & How-to videos at the end of the page (same videos as the course page, #learn).
YT_VIDEO = "5VGg48HSxK0"
# The step-by-step how-to video (APP_MAKER/youtube/watch_both.py), the second frame in the Watch section.
YT_HOWTO = "IO8DsGYRu8o"


class Choose(ChooseTemplate):
    """#landing: the front door. "I speak English / Español" + "I want to learn ..." send people to a course's sales
    page (#learn/<slug> or #es). Below: why speaking beats tapping, the car promise, the gift band, a short FAQ.
    Ads link straight to the course pages, so this page is for people who arrive with no language in mind."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        me = state.me()
        if me:
            state.set_attr(self.band_link, "href", "#home")
            anvil.js.get_dom_node(self.band_link).textContent = "Open your library"
        self.dom_nodes["yt_cover"].addEventListener("click", self._play)
        self.dom_nodes["yt_cover_howto"].addEventListener("click", self._play_howto)
        self._speak("es" if i18n.lang() == "es" or state.store_get("sm.speak") == "es" else "en")

    def _speak(self, lang):
        self.speak_en.classes["on"] = lang == "en"
        self.speak_es.classes["on"] = lang == "es"
        self.learn_en.visible = lang == "en"
        self.learn_es.visible = lang == "es"
        anvil.js.get_dom_node(self.learn_label).textContent = "Quiero aprender" if lang == "es" else "I want to learn"
        state.set_attr(self.learn_label, "lang", lang)

    def speak_click(self, event):
        lang = event.currentTarget.getAttribute("data-speak") or "en"
        state.store_set("sm.speak", lang)
        self._speak(lang)

    def _play(self, event):
        """Swap the video's cover for YouTube's player (privacy-enhanced); nothing loads from YouTube before this click."""
        self.dom_nodes["yt_frame"].innerHTML = (
            '<iframe src="https://www.youtube-nocookie.com/embed/' + YT_VIDEO + '?autoplay=1&rel=0&playsinline=1" '
            'title="Spoken Miles video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>')

    def _play_howto(self, event):
        """Swap the how-to video's cover for YouTube's player (privacy-enhanced); nothing loads from YouTube before this click."""
        self.dom_nodes["yt_frame_howto"].innerHTML = (
            '<iframe src="https://www.youtube-nocookie.com/embed/' + YT_HOWTO + '?autoplay=1&rel=0&playsinline=1" '
            'title="Spoken Miles how-to video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>')

    def leave(self):
        self.road.stop()
