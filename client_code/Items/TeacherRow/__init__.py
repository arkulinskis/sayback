from anvil import *

from ._anvil_designer import TeacherRowTemplate
from ... import state


class TeacherRow(TeacherRowTemplate):
    """A teacher who checked a level (Admin -> Teachers)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self.name.text = it["name"] + (", " + it["about"] if it["about"] else "")
        self.what.text = "%s, %s · checked %s" % (it["course_name"], "trip pack" if it["level"] == 0 else "Level %d" % it["level"], state.short_date(it["checked_on"]))
        state.set_control_attr(self.remove_button, "aria-label", "Remove " + it["name"])

    @handle("remove_button", "click")
    def remove_button_click(self, **event_args):
        if confirm("The site stops showing their name.", title="Remove %s?" % self.item["name"],
                   buttons=[("Cancel", False), ("Remove", True)], role="app-dialog"):
            if state.call("admin_teacher_remove", self.item["id"]):
                self.parent.raise_event("x-changed")
