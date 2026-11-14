"""Oracle: Jodie 14 Nov 2026, the fabricator is EN 1090 registered: a customer's change to the specification
requested at drawing sign-off is recorded on the Change Order form; Revise is for drawing corrections."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from fabrication_works.fabrication_works.doctype.construction_change_order.construction_change_order import (
	make_from_confirmation,
)
from fabrication_works.fabrication_works.doctype.drawing_confirmation.drawing_confirmation import revise
from fabrication_works.portal import respond
from fabrication_works.tests import test_change_order as cco

EMAIL, SENDMAIL = cco.EMAIL, cco.SENDMAIL


class TestChangeFromConfirmation(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cco.TestChangeOrder.setUpClass()

	def tearDown(self):
		frappe.set_user("Administrator")
		super().tearDown()

	def changes_requested(self, notes="Glass balustrade instead of spindles"):
		helper = cco.TestChangeOrder()
		order, pack, confirmation = helper.world(sent_confirmation=True)
		frappe.set_user(EMAIL)
		respond(confirmation.name, "changes", notes=notes)
		frappe.set_user("Administrator")
		confirmation.reload()
		return helper, order, pack, confirmation

	def raise_change(self, confirmation, price=0, days=0):
		doc = make_from_confirmation(confirmation.name)
		doc.update({"customer_email": EMAIL, "price_change": price, "time_change_days": days})
		doc.insert()
		with patch(SENDMAIL):
			doc.submit()
		return doc

	def test_the_change_order_carries_the_order_and_the_customers_note(self):
		_helper, order, pack, confirmation = self.changes_requested()
		doc = make_from_confirmation(confirmation.name)
		self.assertEqual((doc.sales_order, doc.cad_pack, doc.drawing_confirmation), (order.name, pack.name, confirmation.name))
		self.assertIn("Glass balustrade instead of spindles", doc.description_of_changes)
		self.assertIn(confirmation.name, doc.reason_for_change)

	def test_the_customers_note_is_escaped(self):
		_helper, _order, _pack, confirmation = self.changes_requested(notes="<script>x</script> wider")
		self.assertNotIn("<script>", make_from_confirmation(confirmation.name).description_of_changes)

	def test_only_from_a_confirmation_with_changes_requested(self):
		_order, _pack, confirmation = cco.TestChangeOrder().world(sent_confirmation=True)
		with self.assertRaises(frappe.ValidationError) as caught:
			make_from_confirmation(confirmation.name)
		self.assertIn("Sent to customer", str(caught.exception))

	def test_revise_is_refused_while_the_change_order_is_open_and_allowed_after_it_is_cancelled(self):
		_helper, _order, _pack, confirmation = self.changes_requested()
		doc = self.raise_change(confirmation)
		with self.assertRaises(frappe.ValidationError) as caught:
			revise(confirmation.name)
		self.assertIn(doc.name, str(caught.exception))
		with self.assertRaises(frappe.ValidationError):
			make_from_confirmation(confirmation.name)
		doc.cancel()
		self.assertEqual(revise(confirmation.name), f"{confirmation.name}-1")

	def test_a_specification_change_with_no_price_or_time_still_makes_the_new_versions(self):
		helper, order, pack, confirmation = self.changes_requested()
		doc = self.raise_change(confirmation, price=0, days=0)
		helper.approve(doc)
		self.assertIsNone(doc.approval_problem)
		self.assertEqual(doc.sales_order_line, "No price change")
		self.assertEqual(doc.new_cad_pack, f"{pack.name}-1")
		self.assertEqual(doc.new_drawing_confirmation, f"{confirmation.name}-1")
		self.assertEqual(frappe.db.get_value("Drawing Confirmation", confirmation.name, "status"), "Cancelled")
		self.assertEqual(frappe.db.get_value("Drawing Confirmation", doc.new_drawing_confirmation, "status"), "Draft")
		self.assertEqual(frappe.db.get_value("CAD Pack", doc.new_cad_pack, "works_order_no"), pack.name)
		self.assertEqual(frappe.db.get_value("Construction Change Order", doc.name, "drawing_confirmation"), confirmation.name)
		self.assertEqual(len(frappe.get_doc("Sales Order", order.name).items), len(order.items))

	def test_the_change_order_goes_to_the_address_the_customer_answered_from(self):
		"""Found in the 14 Nov UI walk: with no email on the order or pack, the Change Order had none and could not be sent."""
		_helper, _order, pack, confirmation = self.changes_requested()
		frappe.db.set_value("CAD Pack", pack.name, "customer_email", None)
		self.assertEqual(make_from_confirmation(confirmation.name).customer_email, confirmation.customer_email)

	def test_a_second_change_order_for_the_same_request_is_refused_on_save(self):
		"""B195: both people opened Raise Change Order before either saved."""
		_helper, _order, _pack, confirmation = self.changes_requested()
		first, second = make_from_confirmation(confirmation.name), make_from_confirmation(confirmation.name)
		for doc in (first, second):
			doc.update({"customer_email": EMAIL, "price_change": 0})
		first.insert()
		with self.assertRaises(frappe.ValidationError) as caught:
			second.insert()
		self.assertIn(first.name, str(caught.exception))

	def test_a_change_order_from_a_confirmation_revised_meanwhile_is_refused(self):
		_helper, _order, _pack, confirmation = self.changes_requested()
		doc = make_from_confirmation(confirmation.name)
		doc.update({"customer_email": EMAIL, "price_change": 0})
		revise(confirmation.name)
		with self.assertRaises(frappe.ValidationError) as caught:
			doc.insert()
		self.assertIn(confirmation.name, str(caught.exception))

	def test_a_change_order_from_a_confirmation_no_longer_in_changes_requested_is_refused(self):
		_helper, _order, _pack, confirmation = self.changes_requested()
		doc = make_from_confirmation(confirmation.name)
		doc.update({"customer_email": EMAIL, "price_change": 0})
		frappe.db.set_value("Drawing Confirmation", confirmation.name, "status", "Approved")
		with self.assertRaises(frappe.ValidationError) as caught:
			doc.insert()
		self.assertIn("no longer needed", str(caught.exception))

	def test_saving_and_revise_lock_the_confirmation(self):
		from unittest.mock import patch as spy_patch

		_helper, _order, _pack, confirmation = self.changes_requested()
		doc = make_from_confirmation(confirmation.name)
		doc.update({"customer_email": EMAIL, "price_change": 0})
		real = frappe.db.get_value
		locked = []

		def spy(*args, **kwargs):
			if args and args[0] == "Drawing Confirmation" and kwargs.get("for_update"):
				locked.append(args[1])
			return real(*args, **kwargs)

		with spy_patch.object(frappe.db, "get_value", side_effect=spy):
			doc.insert()
		self.assertIn(confirmation.name, locked)
		frappe.delete_doc("Construction Change Order", doc.name)
		locked.clear()
		with spy_patch.object(frappe.db, "get_value", side_effect=spy):
			revise(confirmation.name)
		self.assertIn(confirmation.name, locked)

	def test_drawing_requirement_for_needs_permission_to_make_a_cad_pack(self):
		"""S2: the whitelisted lookup behind the CAD Pack form's category change."""
		from fabrication_works.api import drawing_requirement_for

		self.assertIsNone(drawing_requirement_for("No Such Category"))
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.PermissionError):
			drawing_requirement_for("No Such Category")
