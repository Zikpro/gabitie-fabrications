"""Found in the 14 Nov mouse-and-keyboard walk: cancelling a signed confirmation first showed Frappe's "cancel all
linked documents" dialog for its approved Change Order, hiding the real reason. The form must skip the Change
Order, as the server's before_cancel does."""

import os

import frappe
from frappe.tests.utils import FrappeTestCase


class TestCancelDialog(FrappeTestCase):
	def test_the_forms_skip_change_orders_like_the_server(self):
		for doctype in ("drawing_confirmation", "cad_pack"):
			path = frappe.get_app_path("fabrication_works", "fabrication_works", "doctype", doctype, f"{doctype}.js")
			with open(path) as handle:
				script = handle.read()
			self.assertIn('frm.ignore_doctypes_on_cancel_all = ["Construction Change Order"]', script, doctype)
			py = os.path.join(os.path.dirname(path), f"{doctype}.py")
			with open(py) as handle:
				self.assertIn('self.ignore_linked_doctypes = ("Construction Change Order",)', handle.read(), doctype)
