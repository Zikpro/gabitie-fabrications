"""Oracle: Requirements v1.3 section 5 and the workbook's Drawing confirmation sheet."""

import base64
import io
import json
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import getdate, nowdate, set_request
from frappe.website.serve import get_response
from pypdf import PdfWriter

from fabrication_works.api import make_cad_pack
from fabrication_works.fabrication_works.doctype.drawing_confirmation.drawing_confirmation import (
	SIGN_OFF,
	grant_portal_access,
	make_from_order,
	revise,
)
from fabrication_works.portal import download_drawings, my_confirmations, respond
from fabrication_works.tests.helpers import COMPANY
from fabrication_works.tests.test_make_cad_pack import TestMakeCADPack

def real_pdf():
	writer = PdfWriter()
	writer.add_blank_page(width=200, height=200)
	buffer = io.BytesIO()
	writer.write(buffer)
	return buffer.getvalue()


DRAWING = real_pdf()
SIGNATURE = "data:image/png;base64," + base64.b64encode(b"signature").decode()
SENDMAIL = "frappe.sendmail"
CUSTOMER = "Fabrication Test Customer"
EMAIL = "dc-customer@example.com"
STRANGER = "dc-stranger@example.com"


class TestDrawingConfirmation(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		TestMakeCADPack.setUpClass()

	def tearDown(self):
		frappe.set_user("Administrator")
		super().tearDown()

	def order(self):
		return TestMakeCADPack().order()

	def draft(self, submit_pack=True, requirement=SIGN_OFF):
		order = self.order()
		pack = make_cad_pack(order.name)
		pack.drawing_requirement = requirement
		pack.insert()
		if submit_pack:
			pack.submit()
		doc = make_from_order(order.name)
		doc.customer_email = EMAIL
		doc.insert()
		frappe.get_doc({"doctype": "File", "file_name": f"{doc.name}.pdf", "content": DRAWING, "attached_to_doctype": doc.doctype, "attached_to_name": doc.name, "is_private": 1}).insert(ignore_permissions=True)
		doc.drawings_pdf = frappe.db.get_value("File", {"attached_to_name": doc.name}, "file_url")
		doc.save()
		return doc

	def sent(self):
		doc = self.draft()
		with patch(SENDMAIL):
			doc.submit()
		return doc

	def stranger(self):
		if not frappe.db.exists("User", STRANGER):
			frappe.get_doc({"doctype": "User", "email": STRANGER, "first_name": "Stranger", "user_type": "Website User", "send_welcome_email": 0}).insert(ignore_permissions=True)
		return STRANGER

	def approve(self, doc, **changes):
		rows = [row.name for row in doc.checklist]
		args = {"name": doc.name, "action": "approve", "confirmed": json.dumps(rows), "agreed_by": "A Customer", "signature": SIGNATURE}
		args.update(changes)
		return respond(**args)

	def page(self, name):
		"""Through the website router, with a real request, so the route rule and controller both run."""
		path = f"drawing-confirmation/{name}"
		set_request(method="GET", path=f"/{path}")
		self.addCleanup(lambda: delattr(frappe.local, "request") if hasattr(frappe.local, "request") else None)
		frappe.local.form_dict = frappe._dict()
		frappe.clear_cache()
		return get_response(path)

	# creating
	def test_created_from_the_order_with_the_template_checklist(self):
		doc = self.draft()
		self.assertEqual(doc.status, "Draft")
		self.assertEqual(doc.customer, CUSTOMER)
		self.assertEqual(doc.company, COMPANY)
		self.assertEqual(doc.works_order_no, frappe.db.get_value("CAD Pack", doc.cad_pack, "works_order_no"))
		self.assertEqual(len(doc.checklist), 8)
		self.assertIn("floor to floor height", doc.checklist[0].point)

	def test_refused_without_a_cad_pack(self):
		order = self.order()
		with self.assertRaises(frappe.ValidationError) as caught:
			make_from_order(order.name)
		self.assertIn("no CAD Pack", str(caught.exception))

	def test_refused_when_no_sign_off_is_needed(self):
		order = self.order()
		pack = make_cad_pack(order.name)
		pack.drawing_requirement = "Production drawings only"
		pack.insert()
		with self.assertRaises(frappe.ValidationError) as caught:
			make_from_order(order.name)
		self.assertIn("Production drawings only", str(caught.exception))

	def test_saving_directly_against_a_pack_needing_no_sign_off_is_refused(self):
		order = self.order()
		pack = make_cad_pack(order.name)
		pack.drawing_requirement = "CAD already done"
		pack.insert()
		doc = frappe.get_doc({"doctype": "Drawing Confirmation", "sales_order": order.name, "cad_pack": pack.name, "customer": CUSTOMER, "company": COMPANY})
		with self.assertRaises(frappe.ValidationError) as caught:
			doc.insert()
		self.assertIn("CAD already done", str(caught.exception))

	def test_second_live_confirmation_for_a_pack_is_refused(self):
		doc = self.draft()
		copy = frappe.copy_doc(doc)
		with self.assertRaises(frappe.ValidationError) as caught:
			copy.insert()
		self.assertIn(doc.name, str(caught.exception))

	# sending
	def test_send_needs_the_drawings(self):
		doc = self.draft()
		doc.drawings_pdf = None
		with self.assertRaises(frappe.ValidationError) as caught, patch(SENDMAIL):
			doc.submit()
		self.assertIn("CAD Drawings PDF", str(caught.exception))

	def test_send_needs_a_submitted_cad_pack(self):
		doc = self.draft(submit_pack=False)
		with self.assertRaises(frappe.ValidationError) as caught, patch(SENDMAIL):
			doc.submit()
		self.assertIn(doc.cad_pack, str(caught.exception))

	def test_send_emails_the_link_and_sets_the_order_status(self):
		doc = self.draft()
		with patch(SENDMAIL) as mail:
			doc.submit()
		self.assertEqual(doc.status, "Sent to customer")
		self.assertEqual(mail.call_args.kwargs["recipients"], [EMAIL])
		self.assertIn(f"/drawing-confirmation/{doc.name}", mail.call_args.kwargs["message"])
		self.assertEqual(frappe.db.get_value("Sales Order", doc.sales_order, "drawing_confirmation_status"), "Sent to customer")

	def test_portal_user_holds_no_roles(self):
		frappe.db.delete("Portal User", {"user": EMAIL})
		frappe.db.delete("Has Role", {"parent": EMAIL})
		frappe.clear_cache(user=EMAIL)
		self.sent()
		self.assertEqual(set(frappe.get_roles(EMAIL)) - {"All", "Guest"}, set())
		self.assertEqual(frappe.db.get_value("User", EMAIL, "user_type"), "Website User")

	# who can see it
	def test_portal_user_cannot_read_through_the_standard_api(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		for doctype, name in (("Drawing Confirmation", doc.name), ("Sales Order", doc.sales_order), ("CAD Pack", doc.cad_pack), ("Customer", CUSTOMER)):
			self.assertFalse(frappe.has_permission(doctype, "read", name), doctype)

	def test_list_shows_only_my_own(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		self.assertIn(doc.name, [row.name for row in my_confirmations()])
		frappe.set_user("Administrator")
		self.stranger()
		frappe.set_user(STRANGER)
		self.assertEqual(my_confirmations(), [])

	def test_a_draft_is_not_shown_to_the_customer(self):
		doc = self.draft()
		if not frappe.db.exists("User", EMAIL):
			grant_portal_access(EMAIL)
		frappe.set_user(EMAIL)
		self.assertNotIn(doc.name, [row.name for row in my_confirmations()])
		with self.assertRaises(frappe.PermissionError):
			self.approve(doc)

	def test_email_match_ignores_case_only(self):
		doc = self.draft()
		doc.customer_email = EMAIL.upper()
		doc.save()
		with patch(SENDMAIL):
			doc.submit()
		frappe.set_user(EMAIL)
		self.assertEqual(self.approve(doc), "Approved")

	def test_customer_is_not_added_to_the_portal_users_table(self):
		self.sent()
		self.assertFalse(frappe.db.exists("Portal User", {"parent": CUSTOMER, "user": EMAIL}))

	def test_an_existing_portal_user_of_the_customer_gets_no_access_by_that_alone(self):
		doc = self.sent()
		self.stranger()
		customer = frappe.get_doc("Customer", CUSTOMER)
		customer.append("portal_users", {"user": STRANGER})
		customer.flags.ignore_mandatory = True
		customer.save(ignore_permissions=True)
		frappe.set_user(STRANGER)
		with self.assertRaises(frappe.PermissionError):
			self.approve(doc)

	def test_another_customer_cannot_respond_or_download(self):
		doc = self.sent()
		self.stranger()
		frappe.set_user(STRANGER)
		with self.assertRaises(frappe.PermissionError):
			self.approve(doc)
		with self.assertRaises(frappe.PermissionError):
			download_drawings(doc.name)
		frappe.set_user("Administrator")
		doc.reload()
		self.assertEqual(doc.status, "Sent to customer")

	def test_guest_cannot_respond(self):
		doc = self.sent()
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			self.approve(doc)

	def test_the_customer_can_download_their_drawings(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		download_drawings(doc.name)
		self.assertEqual(frappe.response.filecontent, DRAWING)
		self.assertEqual(frappe.response.type, "download")

	# the pages run their controllers
	def test_page_shows_the_customer_their_confirmation(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		response = self.page(doc.name)
		html = response.get_data(as_text=True)
		self.assertEqual(response.status_code, 200)
		self.assertIn(doc.works_order_no, html)
		self.assertIn("floor to floor height", html)
		self.assertIn("dc-approve", html)

	def list_page(self):
		"""The address the refusal page and sign-in redirect send people to. It returned 404 on the copy."""
		path = "drawing-confirmations"
		set_request(method="GET", path=f"/{path}")
		self.addCleanup(lambda: delattr(frappe.local, "request") if hasattr(frappe.local, "request") else None)
		frappe.local.form_dict = frappe._dict()
		frappe.clear_cache()
		return get_response(path)

	def test_list_page_shows_the_customer_their_own(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		response = self.list_page()
		self.assertEqual(response.status_code, 200)
		self.assertIn(f"/drawing-confirmation/{doc.name}", response.get_data(as_text=True))

	def test_list_page_is_empty_for_someone_else_and_says_so(self):
		doc = self.sent()
		self.stranger()
		frappe.set_user(STRANGER)
		html = self.list_page().get_data(as_text=True)
		self.assertNotIn(doc.name, html)
		self.assertIn("no drawing confirmations yet", html)

	def test_list_page_sends_a_guest_to_sign_in(self):
		self.sent()
		frappe.set_user("Guest")
		response = self.list_page()
		self.assertEqual(response.status_code, 302)
		self.assertIn("redirect-to=/drawing-confirmations", response.headers["Location"])

	def test_account_page_leads_a_signed_in_customer_to_their_confirmations(self):
		"""An emailed sign-in link always lands on /me. Found testing the link on the copy."""
		self.sent()
		frappe.get_single("Portal Settings").sync_menu()
		frappe.set_user(EMAIL)
		set_request(method="GET", path="/me")
		self.addCleanup(lambda: delattr(frappe.local, "request") if hasattr(frappe.local, "request") else None)
		frappe.local.form_dict = frappe._dict()
		frappe.clear_cache()
		self.assertIn("/drawing-confirmations", get_response("me").get_data(as_text=True))

	def test_a_signed_confirmation_cannot_be_cancelled_by_hand(self):
		"""Found on the copy: cancelling it cleared Approved and the date signed from the Sales Order."""
		doc = self.sent()
		frappe.set_user(EMAIL)
		respond(doc.name, "approve", confirmed=[row.name for row in doc.checklist], agreed_by="A Customer", signature=SIGNATURE)
		frappe.set_user("Administrator")
		doc.reload()
		with self.assertRaises(frappe.ValidationError) as caught:
			doc.cancel()
		self.assertIn("Change Order", str(caught.exception))
		self.assertEqual(frappe.db.get_value("Drawing Confirmation", doc.name, "docstatus"), 1)
		self.assertEqual(frappe.db.get_value("Sales Order", doc.sales_order, "drawing_confirmation_status"), "Approved")

	def test_customer_pages_underline_their_links(self):
		"""axe link-in-text-block on the copy: links in a sentence were told apart by colour alone."""
		import os

		www = os.path.join(os.path.dirname(os.path.dirname(__file__)), "www")
		for page in ("drawing_confirmation.html", "drawing_confirmations.html", "change_order.html"):
			with open(os.path.join(www, page)) as handle:
				html = handle.read()
			self.assertIn("portal_style.html", html, page)
			self.assertIn('class="fw-portal"', html, page)

	def test_the_email_says_how_to_sign_in_and_find_it(self):
		doc = self.draft()
		with patch(SENDMAIL) as mail:
			doc.submit()
		message = mail.call_args.kwargs["message"]
		self.assertIn("Login with Email Link", message)
		self.assertIn("Drawing Confirmations", message)

	def test_page_refuses_another_customer_in_a_sentence(self):
		doc = self.sent()
		self.stranger()
		frappe.set_user(STRANGER)
		html = self.page(doc.name).get_data(as_text=True)
		self.assertIn("not available to you", html)
		self.assertNotIn(doc.works_order_no, html)

	def test_page_sends_a_guest_to_sign_in_and_back(self):
		doc = self.sent()
		frappe.set_user("Guest")
		response = self.page(doc.name)
		self.assertEqual(response.status_code, 302)
		self.assertIn(f"redirect-to=/drawing-confirmation/{doc.name}", response.headers["Location"])

	# responding
	def test_approve_needs_every_point_ticked(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.ValidationError) as caught:
			self.approve(doc, confirmed=json.dumps([doc.checklist[0].name]))
		self.assertIn("1 of 8", str(caught.exception))

	def test_approve_needs_a_signature(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		for bad in ("", "javascript:alert(1)", "data:image/png;base64,***"):
			with self.assertRaises(frappe.ValidationError):
				self.approve(doc, signature=bad)

	def test_approve_needs_a_name(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.ValidationError) as caught:
			self.approve(doc, agreed_by=" ")
		self.assertIn("Agreed by", str(caught.exception))

	def test_approve_records_date_and_order_status(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		self.assertEqual(self.approve(doc), "Approved")
		frappe.set_user("Administrator")
		doc.reload()
		self.assertEqual((doc.status, doc.agreed_by), ("Approved", "A Customer"))
		self.assertEqual(getdate(doc.date_signed), getdate(nowdate()))
		self.assertTrue(all(row.confirmed for row in doc.checklist))
		order = frappe.db.get_value("Sales Order", doc.sales_order, ["drawing_confirmation_status", "drawing_confirmation_date_signed"], as_dict=True)
		self.assertEqual(order.drawing_confirmation_status, "Approved")
		self.assertEqual(getdate(order.drawing_confirmation_date_signed), getdate(nowdate()))

	def test_request_changes_needs_a_note(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.ValidationError) as caught:
			respond(doc.name, "changes", notes="  ")
		self.assertIn("what needs to change", str(caught.exception))

	def test_request_changes_records_the_note(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		self.assertEqual(respond(doc.name, "changes", notes="Move the landing"), "Changes requested")
		frappe.set_user("Administrator")
		doc.reload()
		self.assertEqual((doc.status, doc.customer_notes), ("Changes requested", "Move the landing"))
		self.assertIsNone(doc.date_signed)

	def test_a_second_response_is_refused(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		self.approve(doc)
		with self.assertRaises(frappe.ValidationError) as caught:
			respond(doc.name, "changes", notes="Too late")
		self.assertIn("already been recorded", str(caught.exception))

	def test_a_tick_for_another_documents_row_is_ignored(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.ValidationError):
			self.approve(doc, confirmed=json.dumps(["not-a-row"] * 8))

	def test_unknown_action_is_refused(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.ValidationError):
			respond(doc.name, "delete")

	# revising
	def test_revise_cancels_and_amends_both_in_order(self):
		doc = self.sent()
		pack = doc.cad_pack
		frappe.set_user(EMAIL)
		respond(doc.name, "changes", notes="Move the landing")
		frappe.set_user("Administrator")
		new_name = revise(doc.name)
		new = frappe.get_doc("Drawing Confirmation", new_name)
		self.assertEqual(new.name, f"{doc.name}-1")
		self.assertEqual(new.status, "Draft")
		self.assertEqual(new.cad_pack, f"{pack}-1")
		self.assertFalse(new.customer_notes)
		self.assertFalse(new.drawings_pdf)
		self.assertFalse(any(row.confirmed for row in new.checklist))
		self.assertEqual(frappe.db.get_value("CAD Pack", pack, "docstatus"), 2)
		self.assertEqual(frappe.db.get_value("Drawing Confirmation", doc.name, "status"), "Cancelled")
		self.assertEqual(frappe.db.get_value("CAD Pack", new.cad_pack, "works_order_no"), pack)
		self.assertFalse(frappe.db.get_value("Sales Order", doc.sales_order, "drawing_confirmation_status"))

	def test_revise_refused_unless_changes_were_requested(self):
		doc = self.sent()
		with self.assertRaises(frappe.ValidationError) as caught:
			revise(doc.name)
		self.assertIn("Sent to customer", str(caught.exception))

	def test_revise_refused_without_permission(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		respond(doc.name, "changes", notes="x")
		with self.assertRaises(frappe.PermissionError):
			revise(doc.name)

	# wording, print
	def test_settings_seed_does_not_overwrite_a_sites_wording(self):
		from fabrication_works.setup import seed_confirmation_settings

		settings = frappe.get_single("Drawing Confirmation Settings")
		settings.closing = "<p>Our own wording</p>"
		settings.save()
		seed_confirmation_settings()
		self.assertEqual(frappe.db.get_single_value("Drawing Confirmation Settings", "closing"), "<p>Our own wording</p>")
		from fabrication_works.setup import DEFAULT_CLOSING

		settings.closing = DEFAULT_CLOSING
		settings.save()

	def test_print_shows_the_form_wording_and_the_response(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		self.approve(doc)
		frappe.set_user("Administrator")
		html = frappe.get_print("Drawing Confirmation", doc.name)
		for text in ("DRAWING CONFIRMATION", doc.works_order_no, "floor to floor height", "A Customer", COMPANY):
			self.assertIn(text, html)
		self.assertNotIn("{company}", html)

	def test_customer_text_is_escaped_on_the_print(self):
		doc = self.sent()
		frappe.set_user(EMAIL)
		respond(doc.name, "changes", notes="<script>alert(1)</script>")
		frappe.set_user("Administrator")
		self.assertNotIn("<script>alert(1)</script>", frappe.get_print("Drawing Confirmation", doc.name))
