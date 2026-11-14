"""JV-5 (Jodie 14 Nov 2026): the sign-in page offers only email and password."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import set_request
from frappe.website.serve import get_response


class TestSignInPage(FrappeTestCase):
	def login_page(self):
		frappe.set_user("Guest")
		self.addCleanup(frappe.set_user, "Administrator")
		set_request(method="GET", path="/login")
		self.addCleanup(lambda: delattr(frappe.local, "request") if hasattr(frappe.local, "request") else None)
		frappe.local.form_dict = frappe._dict()
		frappe.clear_cache()
		return get_response("login").get_data(as_text=True)

	def on_frappe_cloud(self):
		"""As Frappe Cloud sites are: the framework then adds the button."""
		conf = patch.dict(frappe.conf, {"fc_communication_secret": "x"})
		where = patch("frappe.utils.frappecloud.on_frappecloud", return_value=True)
		conf.start(), where.start()
		self.addCleanup(conf.stop), self.addCleanup(where.stop)

	def test_no_login_with_frappe_cloud(self):
		self.on_frappe_cloud()
		from frappe.www.login import get_context

		html = self.login_page()
		self.assertTrue(get_context(frappe._dict()).get("login_with_frappe_cloud_url"), "the framework offers the button here")
		self.assertIn("login_email", html)
		self.assertNotIn("btn-login-with-frappe-cloud", html)
