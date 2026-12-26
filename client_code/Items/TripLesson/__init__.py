from anvil import *

from ._anvil_designer import TripLessonTemplate
from ... import i18n, router, state


class TripLesson(TripLessonTemplate):
    """One lesson of the trip pack (#trip). item = {n, title, situation, minutes, taste, phrases, done, owned, code, course},
    or only {n, title, plan} while the pack isn't imported."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self.num.text = str(it["n"])
        self.title.text = i18n.pick(it["title"])
        plan = bool(it.get("plan"))
        self.what.visible = self.taste.visible = not plan
        self.play_link.visible = not plan and it["owned"]
        self.tick.visible = not plan and it["done"]
        if plan:
            return
        self.what.text = "%s %s" % (i18n.pick(it["situation"]), i18n.t("{n} minutes, {p} phrases.").replace("{n}", str(it["minutes"])).replace("{p}", str(it["phrases"])))
        self.taste.text = "%s → %s" % (it["taste"][0], it["taste"][1])
        state.set_attr(self.play_link, "href", router.href("lesson", it["course"], it["code"]))
        state.set_attr(self.play_link, "aria-label", i18n.t("Play lesson") + ": " + self.title.text)
