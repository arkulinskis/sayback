from anvil import *

from ._anvil_designer import ReportRowTemplate
from ... import i18n


class ReportRow(ReportRowTemplate):
    """A line this person reported (Parked review). item = a mark from parked_review: prompt, answer, note, report."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self.line.text = "%s → %s" % (it["prompt"], it["answer"])
        self.note.text = "“%s” · %s" % (it["note"], it["code"])
        self.badge.text = {"fixed": i18n.t("Fixed"), "checked": i18n.t("Checked: it's right")}.get(it["report"], i18n.t("We have it"))
