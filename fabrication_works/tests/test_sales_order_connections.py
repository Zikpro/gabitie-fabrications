"""Oracle: Jodie 14 Nov 2026, "need CAD pack to be here also" (the Sales Order's Connections panel)."""

import os

import frappe
from frappe.tests.utils import FrappeTestCase

from fabrication_works.events.sales_order import CAD_DOCUMENTS


class TestSalesOrderConnections(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		from fabrication_works.tests import test_change_order as cco

		cco.TestChangeOrder.setUpClass()  # here, not inside a test: it commits (TEST-LEAK-1)

	def test_the_connections_list_the_cad_documents(self):
		data = frappe.get_meta("Sales Order").get_dashboard_data()
		groups = [g for g in data.transactions if g.get("label") == "CAD Pack"]
		self.assertEqual(len(groups), 1)
		self.assertEqual(groups[0]["items"], CAD_DOCUMENTS)
		self.assertEqual(data.fieldname, "sales_order")
		for doctype in CAD_DOCUMENTS:
			self.assertTrue(frappe.get_meta(doctype).has_field("sales_order"), doctype)
			self.assertNotIn(doctype, (data.non_standard_fieldnames or {}))

	def test_the_plus_runs_the_create_buttons(self):
		path = frappe.get_app_path("fabrication_works", "public", "js", "sales_order.js")
		with open(path) as handle:
			script = handle.read()
		for doctype, label in (("CAD Pack", "CAD Pack"), ("Drawing Confirmation", "Drawing Confirmation"), ("Construction Change Order", "Change Order")):
			self.assertIn(f'"{doctype}": "{label}"', script)
			self.assertIn(f'__("{label}")', script)
		# found in the 14 Nov walk: the panel hides its "+" before these buttons exist, so the script shows it after
		self.assertIn('links.find(`.btn-new[data-doctype="${doctype}"]`).removeClass("hidden")', script)
		self.assertIn("frm.can_create(doctype)", script)
		self.assertTrue(os.path.exists(path))

	def test_every_connection_counts_the_real_documents(self):
		"""Jodie 14 Nov: "check all the connections and links". Counted the way the Connections panel counts."""
		from frappe.desk.notifications import get_open_count

		from fabrication_works.fabrication_works.doctype.construction_change_order.construction_change_order import make_from_confirmation
		from fabrication_works.portal import respond
		from fabrication_works.tests import test_change_order as cco

		order, pack, confirmation = cco.TestChangeOrder().world(sent_confirmation=True)
		frappe.set_user(cco.EMAIL)
		respond(confirmation.name, "changes", notes="Glass balustrade")
		frappe.set_user("Administrator")
		change = make_from_confirmation(confirmation.name)
		change.update({"customer_email": cco.EMAIL, "price_change": 0})
		change.insert()

		def counts(doctype, name):
			found = get_open_count(doctype, name)["count"]["external_links_found"]
			return {row["doctype"]: row["count"] for row in found}

		self.assertEqual({k: v for k, v in counts("Sales Order", order.name).items() if k in CAD_DOCUMENTS}, {"CAD Pack": 1, "Drawing Confirmation": 1, "Construction Change Order": 1})
		self.assertEqual(counts("CAD Pack", pack.name), {"Drawing Confirmation": 1, "Construction Change Order": 1})
		self.assertEqual(counts("Drawing Confirmation", confirmation.name), {"Construction Change Order": 1})
		customer = frappe.db.get_value("Sales Order", order.name, "customer")
		self.assertEqual({k: v for k, v in counts("Customer", customer).items() if k in CAD_DOCUMENTS}.get("Construction Change Order", 0) >= 1, True)
		self.assertGreaterEqual(counts("Customer", customer).get("Drawing Confirmation", 0), 1)
		if pack.quotation:
			self.assertEqual(counts("Quotation", pack.quotation).get("CAD Pack"), 1)
		else:
			self.fail("the test order's CAD Pack has no Quotation, so the Quotation connection is untested")
