"""Oracle: Requirements v1.3 section 6, R3 to R6, R11, and the workbook's Construction Change form."""

import re

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, getdate, nowdate, set_request
from frappe.website.serve import get_response

from unittest.mock import patch

from fabrication_works.api import make_cad_pack
from fabrication_works.fabrication_works.doctype.construction_change_order.construction_change_order import (
	make_from_order,
	retry_approval_steps,
)
from fabrication_works.fabrication_works.doctype.drawing_confirmation.drawing_confirmation import (
	SIGN_OFF,
	make_from_order as make_confirmation,
)
from fabrication_works.portal import (
	download_change_document,
	get_change_order,
	my_change_orders,
	respond_change_order,
)
from fabrication_works.tests.test_drawing_confirmation import DRAWING, SIGNATURE, STRANGER
from fabrication_works.tests.test_make_cad_pack import TestMakeCADPack

SENDMAIL = "frappe.sendmail"
EMAIL = "cco-customer@example.com"
ITEM = "CHANGE-OF-ORDER-TEST"


class TestChangeOrder(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		TestMakeCADPack.setUpClass()
		if not frappe.db.exists("Item", ITEM):
			frappe.get_doc({"doctype": "Item", "item_code": ITEM, "item_name": "Change of order", "item_group": frappe.db.get_value("Item Group", {"is_group": 0}), "stock_uom": frappe.db.get_value("UOM", {}), "is_stock_item": 0}).insert(ignore_permissions=True)
		frappe.db.set_single_value("Drawing Confirmation Settings", "change_order_item", ITEM)
		from fabrication_works.setup import seed_confirmation_settings

		seed_confirmation_settings()
		frappe.clear_document_cache("Drawing Confirmation Settings", "Drawing Confirmation Settings")

	def tearDown(self):
		frappe.set_user("Administrator")
		super().tearDown()

	def world(self, requirement=SIGN_OFF, submit_pack=True, sent_confirmation=False):
		order = TestMakeCADPack().order()
		pack = make_cad_pack(order.name)
		pack.drawing_requirement = requirement
		pack.insert()
		if submit_pack:
			pack.submit()
		confirmation = None
		if sent_confirmation:
			confirmation = make_confirmation(order.name)
			confirmation.customer_email = EMAIL
			confirmation.insert()
			frappe.get_doc({"doctype": "File", "file_name": f"{confirmation.name}.pdf", "content": DRAWING, "attached_to_doctype": confirmation.doctype, "attached_to_name": confirmation.name, "is_private": 1}).insert(ignore_permissions=True)
			confirmation.drawings_pdf = frappe.db.get_value("File", {"attached_to_name": confirmation.name}, "file_url")
			confirmation.save()
			with patch(SENDMAIL):
				confirmation.submit()
		return order, pack, confirmation

	def change(self, order, price=250, days=3, send=True, **values):
		doc = make_from_order(order.name)
		doc.update({"customer_email": EMAIL, "description_of_changes": "<p>Add a landing</p>", "price_change": price, "time_change_days": days, "reason_for_change": "Customer request", **values})
		doc.append("components", {"component": "Landing", "change": "Add one"})
		doc.insert()
		if send:
			with patch(SENDMAIL):
				doc.submit()
		return doc

	def approve(self, doc):
		frappe.set_user(EMAIL)
		status = respond_change_order(doc.name, "approve", agreed_by="A Customer", signature=SIGNATURE)
		frappe.set_user("Administrator")
		doc.reload()
		return status

	def page(self, name):
		path = f"change-order/{name}"
		set_request(method="GET", path=f"/{path}")
		self.addCleanup(lambda: delattr(frappe.local, "request") if hasattr(frappe.local, "request") else None)
		frappe.local.form_dict = frappe._dict()
		frappe.clear_cache()
		return get_response(path)

	# calculation, hand-worked: net total 100, then 250 approved, then 50
	def test_figures_for_a_first_change(self):
		order, _pack, _c = self.world()
		doc = self.change(order, price=250, days=3)
		self.assertEqual((doc.original_price, doc.previous_price_changes, doc.price_change, doc.total_price), (100, 0, 250, 350))
		self.assertEqual((doc.original_time_days, doc.previous_time_changes_days, doc.time_change_days, doc.total_time_days), (30, 0, 3, 33))

	def test_a_new_change_order_shows_its_figures_before_saving(self):
		"""Found on the copy: Original Price read 0.00 on the new form."""
		order, _pack, _c = self.world()
		self.approve(self.change(order, price=250, days=3))
		doc = make_from_order(order.name)
		self.assertTrue(doc.is_new())
		self.assertEqual((doc.original_price, doc.previous_price_changes, doc.total_price), (100, 250, 350))
		self.assertEqual((doc.original_time_days, doc.previous_time_changes_days, doc.total_time_days), (30, 3, 33))

	def test_second_change_counts_the_first_and_keeps_the_original(self):
		order, _pack, _c = self.world()
		self.approve(self.change(order, price=250, days=3))
		second = self.change(order, price=50, days=2)
		self.assertEqual((second.original_price, second.previous_price_changes, second.total_price), (100, 250, 400))
		self.assertEqual((second.original_time_days, second.previous_time_changes_days, second.total_time_days), (30, 3, 35))

	def test_a_change_not_yet_approved_does_not_count(self):
		order, _pack, _c = self.world()
		self.change(order, price=999)
		second = self.change(order, price=50)
		self.assertEqual(second.previous_price_changes, 0)

	# the order line
	def test_approval_adds_the_line_and_keeps_existing_rows(self):
		order, _pack, _c = self.world()
		before = [(row.item_code, row.qty, row.rate) for row in order.items]
		doc = self.change(order, price=250)
		self.approve(doc)
		self.assertEqual(doc.sales_order_line, "Added")
		order.reload()
		self.assertEqual([(row.item_code, row.qty, row.rate) for row in order.items][: len(before)], before)
		line = order.items[-1]
		self.assertEqual((line.item_code, line.qty, line.rate), (ITEM, 1, 250))
		self.assertEqual(flt(order.net_total), 350)
		self.assertEqual(order.docstatus, 1)

	def test_a_reduction_is_a_negative_line(self):
		order, _pack, _c = self.world()
		doc = self.change(order, price=-40)
		self.approve(doc)
		self.assertEqual(doc.sales_order_line, "Added", doc.approval_problem)
		order.reload()
		self.assertEqual((order.items[-1].qty, order.items[-1].rate), (1, -40))
		self.assertEqual(flt(order.net_total), 60)

	def test_new_line_uses_the_orders_warehouse(self):
		order, _pack, _c = self.world()
		self.approve(self.change(order, price=250))
		order.reload()
		self.assertEqual(order.items[-1].warehouse, order.items[0].warehouse)
		self.assertTrue(order.items[-1].warehouse)

	def test_no_price_change_adds_no_line(self):
		order, _pack, _c = self.world()
		count = len(order.items)
		doc = self.change(order, price=0, days=5)
		self.approve(doc)
		self.assertEqual(doc.sales_order_line, "No price change")
		order.reload()
		self.assertEqual(len(order.items), count)

	def test_fully_invoiced_order_is_invoiced_separately(self):
		order, _pack, _c = self.world()
		doc = self.change(order, price=250)
		frappe.db.set_value("Sales Order", order.name, "per_billed", 100)
		self.approve(doc)
		self.assertEqual(doc.sales_order_line, "Invoice separately")
		self.assertEqual(len(frappe.get_all("Sales Order Item", {"parent": order.name, "item_code": ITEM})), 0)

	def test_send_refused_with_a_price_change_and_no_item_set(self):
		order, _pack, _c = self.world()
		doc = self.change(order, price=250, send=False)
		frappe.db.set_single_value("Drawing Confirmation Settings", "change_order_item", None)
		try:
			with self.assertRaises(frappe.ValidationError) as caught, patch(SENDMAIL):
				doc.submit()
			self.assertIn("Change of Order Item", str(caught.exception))
		finally:
			frappe.db.set_single_value("Drawing Confirmation Settings", "change_order_item", ITEM)

	# the CAD Pack and a new confirmation
	def test_approval_revises_the_pack_with_the_same_works_order_no(self):
		order, pack, _c = self.world()
		doc = self.change(order)
		self.approve(doc)
		self.assertEqual(doc.new_cad_pack, f"{pack.name}-1")
		self.assertEqual(frappe.db.get_value("CAD Pack", pack.name, "docstatus"), 2)
		new = frappe.get_doc("CAD Pack", doc.new_cad_pack)
		self.assertEqual((new.docstatus, new.works_order_no, new.version_no), (0, pack.name, 1))

	def test_approval_replaces_a_signed_confirmation_with_a_new_draft(self):
		order, pack, confirmation = self.world(sent_confirmation=True)
		frappe.set_user(EMAIL)
		from fabrication_works.portal import respond

		respond(confirmation.name, "approve", confirmed=[row.name for row in confirmation.checklist], agreed_by="A Customer", signature=SIGNATURE)
		frappe.set_user("Administrator")
		doc = self.change(order)
		self.approve(doc)
		self.assertIsNone(doc.approval_problem)
		self.assertEqual(doc.new_drawing_confirmation, f"{confirmation.name}-1")
		new = frappe.get_doc("Drawing Confirmation", doc.new_drawing_confirmation)
		self.assertEqual((new.status, new.cad_pack), ("Draft", f"{pack.name}-1"))
		self.assertFalse(new.signature)
		self.assertFalse(frappe.db.get_value("Sales Order", order.name, "drawing_confirmation_status"))

	def test_a_confirmation_from_a_change_order_can_still_be_revised(self):
		"""Found on the copy: the Change Order's link to its new confirmation blocked Revise."""
		from fabrication_works.fabrication_works.doctype.drawing_confirmation.drawing_confirmation import revise
		from fabrication_works.portal import respond

		order, pack, confirmation = self.world(sent_confirmation=True)
		doc = self.change(order)
		self.approve(doc)
		frappe.get_doc("CAD Pack", doc.new_cad_pack).submit()
		new = frappe.get_doc("Drawing Confirmation", doc.new_drawing_confirmation)
		frappe.get_doc({"doctype": "File", "file_name": f"{new.name}.pdf", "content": DRAWING, "attached_to_doctype": new.doctype, "attached_to_name": new.name, "is_private": 1}).insert(ignore_permissions=True)
		new.drawings_pdf = frappe.db.get_value("File", {"attached_to_name": new.name}, "file_url")
		new.save()
		with patch(SENDMAIL):
			new.submit()
		frappe.set_user(EMAIL)
		respond(new.name, "changes", notes="Move it")
		frappe.set_user("Administrator")
		self.assertEqual(revise(new.name), f"{confirmation.name}-2")
		self.assertEqual(frappe.db.get_value("CAD Pack", f"{pack.name}-2", "works_order_no"), pack.name)

	def test_a_draft_pack_is_left_for_editing(self):
		order, pack, _c = self.world(submit_pack=False)
		doc = self.change(order)
		self.approve(doc)
		self.assertEqual(doc.new_cad_pack, pack.name)
		self.assertEqual(frappe.db.get_value("CAD Pack", pack.name, "docstatus"), 0)

	def test_a_second_change_revises_the_latest_version(self):
		order, pack, _c = self.world()
		first = self.change(order)
		self.approve(first)
		frappe.get_doc("CAD Pack", first.new_cad_pack).submit()
		second = self.change(order, price=10)
		self.approve(second)
		self.assertEqual(second.new_cad_pack, f"{pack.name}-2")

	def test_an_approved_change_order_does_not_block_a_later_cancel_of_the_pack(self):
		order, _pack, _c = self.world()
		first = self.change(order)
		self.approve(first)
		new = frappe.get_doc("CAD Pack", first.new_cad_pack)
		new.submit()
		new.cancel()
		self.assertEqual(frappe.db.get_value("CAD Pack", new.name, "docstatus"), 2)

	# a failed step
	def test_a_failed_line_keeps_the_signature_and_can_be_retried(self):
		order, pack, _c = self.world()
		doc = self.change(order, price=250)
		with patch(
			"fabrication_works.fabrication_works.doctype.construction_change_order.construction_change_order.update_child_qty_rate",
			side_effect=frappe.ValidationError("Line refused"),
		):
			self.approve(doc)
		self.assertEqual((doc.status, doc.sales_order_line), ("Approved", "Failed"))
		self.assertTrue(doc.signature)
		self.assertIn("Line refused", doc.approval_problem)
		self.assertEqual(doc.new_cad_pack, f"{pack.name}-1")
		self.assertIsNone(retry_approval_steps(doc.name))
		doc.reload()
		self.assertEqual(doc.sales_order_line, "Added")
		self.assertEqual(len(frappe.get_all("Sales Order Item", {"parent": order.name, "item_code": ITEM})), 1)
		self.assertEqual(doc.new_cad_pack, f"{pack.name}-1")

	def test_retry_refused_unless_approved_and_permitted(self):
		order, _pack, _c = self.world()
		doc = self.change(order)
		with self.assertRaises(frappe.ValidationError):
			retry_approval_steps(doc.name)
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.PermissionError):
			retry_approval_steps(doc.name)

	def test_an_approved_change_order_cannot_be_cancelled(self):
		order, _pack, _c = self.world()
		doc = self.change(order)
		self.approve(doc)
		with self.assertRaises(frappe.ValidationError) as caught:
			doc.cancel()
		self.assertIn("Raise another Change Order", str(caught.exception))

	# who can see it
	def test_customer_ends_as_they_began_after_approving(self):
		order, _pack, _c = self.world()
		doc = self.change(order)
		frappe.set_user(EMAIL)
		respond_change_order(doc.name, "approve", agreed_by="A Customer", signature=SIGNATURE)
		self.assertEqual(frappe.session.user, EMAIL)
		self.assertEqual(set(frappe.get_roles(EMAIL)) - {"All", "Guest"}, set())

	def test_another_person_cannot_see_or_respond(self):
		order, _pack, _c = self.world()
		doc = self.change(order)
		if not frappe.db.exists("User", STRANGER):
			frappe.get_doc({"doctype": "User", "email": STRANGER, "first_name": "Stranger", "user_type": "Website User", "send_welcome_email": 0}).insert(ignore_permissions=True)
		frappe.set_user(STRANGER)
		self.assertEqual(my_change_orders(), [])
		with self.assertRaises(frappe.PermissionError):
			get_change_order(doc.name)
		with self.assertRaises(frappe.PermissionError):
			respond_change_order(doc.name, "approve", agreed_by="X", signature=SIGNATURE)
		html = self.page(doc.name).get_data(as_text=True)
		self.assertIn("not available to you", html)
		self.assertNotIn("Add a landing", html)

	def test_supporting_document_is_served_only_to_its_customer(self):
		order, _pack, _c = self.world()
		doc = self.change(order, send=False)
		file_doc = frappe.get_doc({"doctype": "File", "file_name": f"{doc.name}.pdf", "content": DRAWING, "attached_to_doctype": doc.doctype, "attached_to_name": doc.name, "is_private": 1}).insert(ignore_permissions=True)
		doc.append("supporting_documents", {"description": "Revised sketch", "attachment": file_doc.file_url})
		doc.save()
		with patch(SENDMAIL):
			doc.submit()
		row = doc.supporting_documents[0].name
		frappe.set_user(EMAIL)
		download_change_document(doc.name, row)
		self.assertEqual(frappe.response.filecontent, DRAWING)
		with self.assertRaises(frappe.ValidationError):
			download_change_document(doc.name, "not-a-row")
		frappe.set_user(STRANGER)
		with self.assertRaises(frappe.PermissionError):
			download_change_document(doc.name, row)

	def test_guest_is_sent_to_sign_in(self):
		order, _pack, _c = self.world()
		doc = self.change(order)
		frappe.set_user("Guest")
		response = self.page(doc.name)
		self.assertEqual(response.status_code, 302)
		self.assertIn(f"redirect-to=/change-order/{doc.name}", response.headers["Location"])

	def test_page_shows_the_customer_the_change_and_the_figures(self):
		order, _pack, _c = self.world()
		doc = self.change(order)
		frappe.set_user(EMAIL)
		response = self.page(doc.name)
		html = response.get_data(as_text=True)
		self.assertEqual(response.status_code, 200)
		for text in ("Add a landing", "New total", "dc-approve", "350"):
			self.assertIn(text, html)

	# responses
	def test_customer_list_tells_two_changes_on_one_order_apart(self):
		"""Found on the copy: two change orders on one order showed as identical rows."""
		order, _pack, _confirmation = self.world()
		first, second = self.change(order, price=250), self.change(order, price=-40)
		frappe.set_user(EMAIL)
		set_request(method="GET", path="/drawing-confirmations")
		self.addCleanup(lambda: delattr(frappe.local, "request") if hasattr(frappe.local, "request") else None)
		frappe.local.form_dict = frappe._dict()
		frappe.clear_cache()
		html = get_response("drawing-confirmations").get_data(as_text=True)
		for text in (first.name, second.name, "250.00", "-40.00", "Change (before VAT)"):
			self.assertIn(text, html)

	def test_customer_list_fits_a_phone(self):
		"""Axe walk on dev (1 Dec 2026): at 390 px the confirmations table was 552 px wide, so the whole page scrolled
		sideways. Each table now scrolls inside its own box (Bootstrap table-responsive)."""
		order, _pack, _confirmation = self.world()
		self.change(order, price=250)
		frappe.set_user(EMAIL)
		set_request(method="GET", path="/drawing-confirmations")
		self.addCleanup(lambda: delattr(frappe.local, "request") if hasattr(frappe.local, "request") else None)
		frappe.local.form_dict = frappe._dict()
		frappe.clear_cache()
		html = get_response("drawing-confirmations").get_data(as_text=True)
		tables = html.count("<table")
		self.assertGreater(tables, 0, "the change orders list must be on the page")  # B208
		self.assertEqual(len(re.findall(r'<div class="table-responsive">\s*<table', html)), tables, html[:600])
		# and the confirmations list, which shows only once one is sent: in the page's own template
		with open(frappe.get_app_path("fabrication_works", "www", "drawing_confirmations.html")) as handle:
			template = re.sub(r"\{#.*?#\}", "", handle.read(), flags=re.S)
		self.assertEqual(template.count("<table"), 2)
		self.assertEqual(len(re.findall(r'<div class="table-responsive">\s*<table', template)), 2)

	def test_an_answer_locks_the_record_before_reading_its_status(self):
		"""Two answers at the same moment: the second must wait for the first and get a sentence, not a timestamp error."""
		import fabrication_works.portal as portal

		order, _pack, _c = self.world()
		doc = self.change(order)
		calls = []
		real = frappe.db.get_value

		def spy(*args, **kwargs):
			if args and args[0] == "Construction Change Order":
				calls.append(kwargs.get("for_update"))
			return real(*args, **kwargs)

		frappe.set_user(EMAIL)
		with patch.object(portal.frappe.db, "get_value", side_effect=spy):
			respond_change_order(doc.name, "changes", notes="Please move it")
		frappe.set_user("Administrator")
		self.assertIn(True, calls)

	def test_portal_buttons_cannot_send_twice(self):
		import os

		path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates", "includes", "portal_response.html")
		with open(path) as handle:
			script = handle.read()
		self.assertIn("button.disabled = true", script)

	def test_approve_needs_a_name_and_signature(self):
		order, _pack, _c = self.world()
		doc = self.change(order)
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.ValidationError):
			respond_change_order(doc.name, "approve", agreed_by="", signature=SIGNATURE)
		with self.assertRaises(frappe.ValidationError):
			respond_change_order(doc.name, "approve", agreed_by="A", signature="")

	def test_changes_need_a_note_and_add_nothing_to_the_order(self):
		order, pack, _c = self.world()
		doc = self.change(order)
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.ValidationError):
			respond_change_order(doc.name, "changes", notes=" ")
		self.assertEqual(respond_change_order(doc.name, "changes", notes="Too dear"), "Changes requested")
		frappe.set_user("Administrator")
		self.assertEqual(frappe.db.get_value("CAD Pack", pack.name, "docstatus"), 1)
		self.assertEqual(len(frappe.get_all("Sales Order Item", {"parent": order.name, "item_code": ITEM})), 0)

	def test_a_second_response_is_refused(self):
		order, _pack, _c = self.world()
		doc = self.change(order)
		self.approve(doc)
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.ValidationError):
			respond_change_order(doc.name, "approve", agreed_by="A", signature=SIGNATURE)

	def test_amending_clears_the_old_response(self):
		order, _pack, _c = self.world()
		doc = self.change(order)
		frappe.set_user(EMAIL)
		respond_change_order(doc.name, "changes", notes="Too dear")
		frappe.set_user("Administrator")
		doc.reload()
		doc.cancel()
		copy = frappe.copy_doc(doc)
		copy.docstatus = 0
		copy.amended_from = doc.name
		copy.insert()
		self.assertEqual(copy.status, "Draft")
		self.assertFalse(copy.customer_notes)

	# creating and printing
	def test_refused_without_a_cad_pack(self):
		order = TestMakeCADPack().order()
		with self.assertRaises(frappe.ValidationError) as caught:
			make_from_order(order.name)
		self.assertIn("no CAD Pack", str(caught.exception))

	def test_print_has_the_form_sections_and_figures(self):
		order, _pack, _c = self.world()
		doc = self.change(order)
		self.approve(doc)
		html = frappe.get_print("Construction Change Order", doc.name)
		for text in ("CONSTRUCTION CHANGE ORDER", "Change Request Overview", "Change in Contract Price", "Change in Contract Times", "Net Changes of Previous Change Orders", "A Customer", "Landing"):
			self.assertIn(text, html)
		self.assertEqual(getdate(doc.date_signed), getdate(nowdate()))

	def test_customer_text_is_escaped_on_the_print(self):
		order, _pack, _c = self.world()
		doc = self.change(order)
		frappe.set_user(EMAIL)
		respond_change_order(doc.name, "changes", notes="x")
		frappe.set_user("Administrator")
		frappe.db.set_value("Construction Change Order", doc.name, "reason_for_change", "<script>alert(1)</script>")
		self.assertNotIn("<script>alert(1)</script>", frappe.get_print("Construction Change Order", doc.name))


class TestApprovedTimeMovesDispatch(FrappeTestCase):
	"""JV-3 and JV-4 (Jodie 14 Nov 2026). Oracle, hand-worked on the test Holiday List: order Mon 2 Nov 2026,
	25 + 5 working days finish Mon 14 Dec, dispatch Fri 18 Dec. +5 days: 15-18 Dec, closure 21 Dec to 1 Jan,
	Mon 4 Jan, so dispatch Fri 8 Jan 2027. -3 days: Wed 9 Dec, dispatch Fri 11 Dec."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		TestChangeOrder.setUpClass()

	# the Change Order world, without running its tests again
	world, change, approve = TestChangeOrder.world, TestChangeOrder.change, TestChangeOrder.approve

	def tearDown(self):
		frappe.set_user("Administrator")
		super().tearDown()

	def test_an_approved_time_change_moves_the_new_versions_dispatch_date(self):
		order, pack, _c = self.world()
		self.assertEqual(getdate(pack.dispatch_date), getdate("2026-12-18"))
		doc = self.change(order, price=0, days=5)
		self.approve(doc)
		new = frappe.get_doc("CAD Pack", doc.new_cad_pack)
		self.assertEqual((new.fabrication_working_days, new.finishing_working_days, new.change_order_days), (25, 5, 5))
		self.assertEqual(getdate(new.dispatch_date), getdate("2027-01-08"))

	def test_the_next_change_order_does_not_count_the_time_twice(self):
		order, _pack, _c = self.world()
		first = self.change(order, price=0, days=5)
		self.approve(first)
		frappe.get_doc("CAD Pack", first.new_cad_pack).submit()
		second = self.change(order, price=0, days=2, send=False)
		self.assertEqual((second.original_time_days, second.previous_time_changes_days, second.total_time_days), (30, 5, 37))

	def test_a_draft_pack_takes_the_approved_time_at_once(self):
		order, pack, _c = self.world(submit_pack=False)
		self.approve(self.change(order, price=0, days=5))
		self.assertEqual(getdate(frappe.db.get_value("CAD Pack", pack.name, "dispatch_date")), getdate("2027-01-08"))

	def test_time_taken_off_brings_the_dispatch_forward(self):
		order, pack, _c = self.world(submit_pack=False)
		self.approve(self.change(order, price=0, days=-3))
		self.assertEqual(getdate(frappe.db.get_value("CAD Pack", pack.name, "dispatch_date")), getdate("2026-12-11"))

	def test_a_change_not_yet_approved_does_not_move_the_dispatch(self):
		order, pack, _c = self.world(submit_pack=False)
		self.change(order, price=0, days=5)
		pack.reload()
		pack.save()
		self.assertEqual((pack.change_order_days, getdate(pack.dispatch_date)), (0, getdate("2026-12-18")))

	def test_issuing_the_pack_sets_the_orders_delivery_date(self):
		order, pack, _c = self.world()
		order.reload()
		self.assertEqual(getdate(order.delivery_date), getdate("2026-12-18"))
		self.assertEqual({getdate(row.delivery_date) for row in order.items}, {getdate("2026-12-18")})
		comment = frappe.db.get_value("Comment", {"reference_doctype": "Sales Order", "reference_name": order.name, "comment_type": "Info"}, "content")
		self.assertIn(pack.name, comment)

	def test_issuing_the_revised_pack_moves_the_orders_delivery_date(self):
		order, _pack, _c = self.world()
		doc = self.change(order, price=0, days=5)
		self.approve(doc)
		self.assertEqual(getdate(frappe.db.get_value("Sales Order", order.name, "delivery_date")), getdate("2026-12-18"))
		frappe.get_doc("CAD Pack", doc.new_cad_pack).submit()
		order.reload()
		self.assertEqual(getdate(order.delivery_date), getdate("2027-01-08"))
		self.assertEqual({getdate(row.delivery_date) for row in order.items}, {getdate("2027-01-08")})

	def test_a_draft_pack_leaves_the_orders_delivery_date(self):
		order, _pack, _c = self.world(submit_pack=False)
		self.assertEqual(getdate(frappe.db.get_value("Sales Order", order.name, "delivery_date")), getdate("2027-01-29"))
