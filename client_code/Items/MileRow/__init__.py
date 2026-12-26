from anvil import *

from ._anvil_designer import MileRowTemplate
from ... import courses, i18n


class MileRow(MileRowTemplate):
    """One language in the mile log. item = {target, minutes, share (of the longest), dist}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        name = str(courses.TARGET_NAMES[i18n.lang()][it["target"]])
        self.lang.text = name[:1].upper() + name[1:]
        self.minutes.text = i18n.t("{n} minutes").replace("{n}", "{:,}".format(it["minutes"]))
        self.dist.text = it["dist"]
        self.dist.visible = bool(it["dist"])
        self.fill.style["transform"] = "scaleX(%.3f)" % max(0.02, it["share"])
