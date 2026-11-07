"""Add the portal menu entry, and the sign-in help to wording still as the app first set it. Safe to run twice."""

import frappe

from fabrication_works.setup import DEFAULT_EMAIL

FIRST_WORDING = "<p>Your CAD drawings are ready for you to check. Please open the link below, sign in with this email address, and let us know whether to go ahead.</p>"


def execute():
	settings = frappe.get_single("Portal Settings")
	settings.sync_menu()
	message = frappe.db.get_single_value("Drawing Confirmation Settings", "email_message")
	if message == FIRST_WORDING:
		frappe.db.set_single_value("Drawing Confirmation Settings", "email_message", DEFAULT_EMAIL)
	frappe.clear_cache()
