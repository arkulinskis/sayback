from anvil import *

from ._anvil_designer import ReportAdminRowTemplate
from ... import state


class ReportAdminRow(ReportAdminRowTemplate):
    """A line a listener reported (Admin -> Line reports): where it is, their words, and the answer they see."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self.line.text = "%s → %s" % (it["prompt"], it["answer"])
        self.note.text = "“%s”" % it["note"]
        self.where.text = "%s %s at %s · %s" % (it["course"], it["code"], it["at"], it["email"])
        self.status.items = [("Open", "open"), ("Fixed", "fixed"), ("Checked: it's right", "checked")]
        self.status.selected_value = it["report"]
        state.set_control_attr(self.status, "aria-label", "Status")

    @handle("status", "change")
    def status_change(self, **event_args):
        if state.call("admin_report_status", self.item["id"], self.status.selected_value):
            self.parent.raise_event("x-changed")
