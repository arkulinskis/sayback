from anvil import *

from ._anvil_designer import QuebecTemplate
from ... import i18n, state


class Quebec(QuebecTemplate):
    """#quebec: a question, not a product. The Québec French course is written (first unit, private) but has no voice
    yet, so nothing is sold here: people who want it leave an email (join_waitlist, code en-qc)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.heading, 1)
        i18n.texts(self, "heading", "wait_button", "wait_done")
        self.email_box.text = (state.me() or {}).get("email") or ""
        state.set_control_attr(self.email_box, "autocomplete", "email")
        state.set_control_attr(self.email_box, "aria-label", i18n.t("Your email"))

    @handle("wait_button", "click")
    def wait_button_click(self, **event_args):
        r = state.call("join_waitlist", self.email_box.text or "", "en-qc", "quebec page")
        if r:
            self.wait_ask.visible = False
            self.wait_done.visible = True
