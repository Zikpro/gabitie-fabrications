# Copyright (c) 2026, Zikpro Ltd and contributors
# For license information, please see license.txt

import json

import frappe
from erpnext.controllers.accounts_controller import update_child_qty_rate
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, get_url, nowdate, strip_html

from fabrication_works.api import existing_live_pack
from fabrication_works.setup import SIGN_IN_HELP
from fabrication_works.fabrication_works.doctype.drawing_confirmation.drawing_confirmation import (
	APPROVED,
	CANCELLED,
	CHANGES,
	DRAFT,
	SENT,
	grant_portal_access,
	revise_confirmation,
)

ADDED, NO_CHANGE, SEPARATE, FAILED = "Added", "No price change", "Invoice separately", "Failed"


class ConstructionChangeOrder(Document):
	def before_insert(self):
		# An amended copy carries everything; the customer's response belongs to the old version.
		self.customer_notes = self.agreed_by = self.signature = self.date_signed = None
		self.sales_order_line = self.new_cad_pack = self.new_drawing_confirmation = self.approval_problem = None

	def validate(self):
		if self.docstatus == 0:
			self.status = DRAFT
			self.check_confirmation()
			self.fill_from_order()
			self.calculate()

	def check_confirmation(self):
		"""B195: two people (or a double click) raising from the same confirmation, or a Revise in between.
		The confirmation row is locked, as Revise locks it, so the checks below cannot interleave."""
		if not self.drawing_confirmation:
			return
		status = frappe.db.get_value("Drawing Confirmation", self.drawing_confirmation, "status", for_update=True)
		other = open_change_for(self.drawing_confirmation, ignore=self.name)
		if other:
			frappe.throw(_("Change Order {0} is already open for the changes requested on {1}.").format(other, self.drawing_confirmation))
		if self.is_new() and status != CHANGES:
			frappe.throw(
				_("{0} is now {1}, so this Change Order is no longer needed. Raise one from its latest version if the customer still wants the change.").format(
					self.drawing_confirmation, status
				)
			)

	def fill_from_order(self):
		order = frappe.db.get_value("Sales Order", self.sales_order, ["customer", "customer_name", "company", "currency"], as_dict=True)
		pack = frappe.db.get_value("CAD Pack", self.cad_pack, ["works_order_no", "sales_order"], as_dict=True)
		if pack.sales_order != self.sales_order:
			frappe.throw(_("CAD Pack {0} belongs to Sales Order {1}, not {2}.").format(self.cad_pack, pack.sales_order, self.sales_order))
		self.update(
			{
				"customer": order.customer,
				"customer_name": order.customer_name,
				"company": order.company,
				"currency": order.currency,
				"works_order_no": pack.works_order_no,
			}
		)

	def earlier_approved(self):
		return frappe.get_all(
			"Construction Change Order",
			filters={"sales_order": self.sales_order, "status": APPROVED, "docstatus": 1, "name": ("!=", self.name or "")},
			fields=["price_change", "time_change_days", "sales_order_line"],
		)

	def calculate(self):
		"""As the workbook's form: original, earlier changes, this change, total."""
		earlier = self.earlier_approved()
		already_on_order = sum(flt(row.price_change) for row in earlier if row.sales_order_line == ADDED)
		net_total = flt(frappe.db.get_value("Sales Order", self.sales_order, "net_total"))
		self.original_price = flt(net_total - already_on_order, 2)
		self.previous_price_changes = flt(sum(flt(row.price_change) for row in earlier), 2)
		self.total_price = flt(flt(self.original_price) + flt(self.previous_price_changes) + flt(self.price_change), 2)
		days = frappe.db.get_value("CAD Pack", self.cad_pack, ["fabrication_working_days", "finishing_working_days"], as_dict=True)
		self.original_time_days = cint(days.fabrication_working_days) + cint(days.finishing_working_days)
		self.previous_time_changes_days = sum(cint(row.time_change_days) for row in earlier)
		self.total_time_days = self.original_time_days + self.previous_time_changes_days + cint(self.time_change_days)

	def before_submit(self):
		missing = []
		if not self.customer_email:
			missing.append(_("the Customer Email"))
		if not strip_html(self.description_of_changes or "").strip():
			missing.append(_("the Description of Changes"))
		if missing:
			frappe.throw(_("Add {0} before sending this to the customer.").format(", ".join(missing)))
		if flt(self.price_change) and not self.change_order_item():
			frappe.throw(_("Set the Change of Order Item on Drawing Confirmation Settings before sending a price change."))
		self.status = SENT

	def on_submit(self):
		grant_portal_access(self.customer_email)
		self.send_email()

	def before_cancel(self):
		if self.status == APPROVED:
			frappe.throw(
				_("{0} is approved, and its changes are already on the order. Raise another Change Order to reverse it.").format(self.name)
			)
		self.status = CANCELLED

	def on_cancel(self):
		"""Nothing to undo: only approval creates records, and before_cancel refuses an approved one."""

	def change_order_item(self):
		return frappe.db.get_single_value("Drawing Confirmation Settings", "change_order_item")

	def send_email(self):
		link = get_url(f"/change-order/{self.name}")
		frappe.sendmail(
			recipients=[self.customer_email],
			subject=_("Change order for {0}").format(self.works_order_no),
			message="<p>{}</p>{}<p><a href='{}'>{}</a></p>".format(
				_("A change to your order needs your approval. Please open the link below."),
				SIGN_IN_HELP,
				link,
				_("View and respond to your change order"),
			),
			reference_doctype=self.doctype,
			reference_name=self.name,
		)

	def add_order_line(self):
		"""R5, R6: a line for the price change, negative for a reduction, before VAT."""
		if not flt(self.price_change):
			return NO_CHANGE
		order = frappe.get_doc("Sales Order", self.sales_order)
		if order.status == "Closed" or flt(order.per_billed) >= 100 or flt(order.per_delivered) >= 100:
			return SEPARATE
		# Update Items removes any row left out of this list, so every existing row is sent back.
		rows = [
			{
				"docname": row.name,
				"name": row.name,
				"item_code": row.item_code,
				"qty": row.qty,
				"rate": row.rate,
				"uom": row.uom,
				"conversion_factor": row.conversion_factor,
				"delivery_date": row.delivery_date,
				"idx": row.idx,
			}
			for row in order.items
		]
		item = frappe.db.get_value("Item", self.change_order_item(), ["name", "stock_uom"], as_dict=True)
		rows.append(
			{
				"item_code": item.name,
				"qty": 1,
				"rate": flt(self.price_change, 2),
				"uom": item.stock_uom,
				"conversion_factor": 1,
				"delivery_date": order.delivery_date,
				# ERPNext asks for one on every Sales Order row, even a non-stock item.
				"warehouse": order.get("set_warehouse") or next((row.warehouse for row in order.items if row.warehouse), None),
				"idx": len(rows) + 1,
			}
		)
		update_child_qty_rate("Sales Order", json.dumps(rows, default=str), order.name)
		return ADDED

	def revise_pack(self):
		"""R4, R11: a new CAD Pack version for the changed specification, and a new confirmation if there was one."""
		pack_name = existing_live_pack(self.sales_order)
		if not pack_name:
			return None, None
		pack = frappe.get_doc("CAD Pack", pack_name)
		if pack.docstatus == 0:
			pack.save()  # JV-3: the draft's dispatch date takes in this approved time change
			return pack.name, None
		confirmation_name = frappe.db.get_value("Drawing Confirmation", {"cad_pack": pack.name, "docstatus": ("<", 2)})
		confirmation = frappe.get_doc("Drawing Confirmation", confirmation_name) if confirmation_name else None
		if confirmation and confirmation.docstatus == 1:
			new = revise_confirmation(confirmation)
			return new.cad_pack, new.name
		pack.cancel()
		new_pack = frappe.copy_doc(pack)
		new_pack.docstatus = 0
		new_pack.amended_from = pack.name
		new_pack.insert()
		if confirmation:
			confirmation.cad_pack = new_pack.name
			confirmation.save()
			return new_pack.name, confirmation.name
		return new_pack.name, None

	def run_approval_steps(self):
		"""If a step fails, the customer's signature stands; staff see the reason and can retry."""
		problems = []
		self.calculate()
		if self.sales_order_line in (None, "", FAILED):
			frappe.db.savepoint("change_order_line")
			try:
				self.sales_order_line = self.add_order_line()
			except Exception as error:
				frappe.db.rollback(save_point="change_order_line")
				self.log_error("Change Order: Sales Order line not added")
				self.sales_order_line = FAILED
				problems.append(_("Sales Order line: {0}").format(strip_html(str(error))))
		if not self.new_cad_pack:
			frappe.db.savepoint("change_order_pack")
			try:
				self.new_cad_pack, self.new_drawing_confirmation = self.revise_pack()
			except Exception as error:
				frappe.db.rollback(save_point="change_order_pack")
				self.log_error("Change Order: CAD Pack not revised")
				problems.append(_("CAD Pack: {0}").format(strip_html(str(error))))
		self.approval_problem = "\n".join(problems) or None
		# cad_pack keeps the version this change was raised against, which is now cancelled.
		self.flags.ignore_links = True
		self.save(ignore_permissions=True)


def record_response(doc, approved, notes, agreed_by, signature):
	"""The customer holds no roles, so the steps that follow approval run as the system, on purpose."""
	customer_user = frappe.session.user
	doc.customer_notes = notes
	if approved:
		doc.status, doc.agreed_by, doc.signature, doc.date_signed = APPROVED, agreed_by, signature, nowdate()
	else:
		doc.status = CHANGES
	doc.save(ignore_permissions=True)
	doc.add_comment("Info", _("{0} by {1}").format(doc.status, customer_user))
	if approved:
		frappe.set_user("Administrator")
		try:
			doc.run_approval_steps()
		finally:
			frappe.set_user(customer_user)


@frappe.whitelist()
def make_from_order(source_name: str):
	"""A new, unsaved Change Order for the order's live CAD Pack."""
	order = frappe.get_doc("Sales Order", source_name)
	order.check_permission("read")
	frappe.has_permission("Construction Change Order", "create", throw=True)
	if order.docstatus != 1:
		frappe.throw(_("Submit Sales Order {0} before creating a Change Order.").format(order.name))
	pack_name = existing_live_pack(order.name)
	if not pack_name:
		frappe.throw(_("Sales Order {0} has no CAD Pack yet. Create that first.").format(order.name))
	pack = frappe.db.get_value("CAD Pack", pack_name, ["customer_company_name", "customer_location", "customer_tel", "customer_email", "works_order_no"], as_dict=True)
	doc = frappe.new_doc("Construction Change Order")
	doc.update(
		{
			"sales_order": order.name,
			"cad_pack": pack_name,
			"company": order.company,
			"currency": order.currency,
			"customer": order.customer,
			"customer_name": order.customer_name,
			"works_order_no": pack.works_order_no,
			"customer_company_name": pack.customer_company_name,
			"customer_location": pack.customer_location,
			"customer_tel": pack.customer_tel,
			"customer_email": pack.customer_email or order.get("contact_email") or frappe.db.get_value("Customer", order.customer, "email_id"),
		}
	)
	# Found on the copy: a new form showed Original Price 0.00 until it was saved.
	doc.calculate()
	return doc


def open_change_for(confirmation, ignore=None):
	"""A Change Order raised from this confirmation that is still in progress, or None."""
	filters = {"drawing_confirmation": confirmation, "docstatus": ("<", 2), "status": ("not in", (APPROVED, CANCELLED))}
	if ignore:
		filters["name"] = ("!=", ignore)
	return frappe.db.get_value("Construction Change Order", filters)


@frappe.whitelist()
def make_from_confirmation(source_name: str):
	"""EN 1090: a customer's change to the specification at sign-off is recorded as a Change Order.
	A new, unsaved Change Order for that order, carrying the customer's note."""
	confirmation = frappe.get_doc("Drawing Confirmation", source_name)
	confirmation.check_permission("read")
	if confirmation.docstatus != 1 or confirmation.status != CHANGES:
		frappe.throw(
			_("A Change Order is raised from a confirmation with changes requested. {0} is {1}.").format(
				confirmation.name, confirmation.status
			)
		)
	existing = open_change_for(confirmation.name)
	if existing:
		frappe.throw(_("Change Order {0} is already open for these changes.").format(existing))
	doc = make_from_order(confirmation.sales_order)
	notes = strip_html(confirmation.customer_notes or "").strip()
	doc.update(
		{
			"drawing_confirmation": confirmation.name,
			"change_form_date": nowdate(),
			"change_requested_by": confirmation.customer_name,
			"description_of_changes": "<p>{}</p>".format(frappe.utils.escape_html(notes)) if notes else None,
			"reason_for_change": _("Customer requested changes at drawing sign-off ({0}).").format(confirmation.name),
		}
	)
	# The customer answered the confirmation at this address; the order or pack may hold none (found in the UI walk).
	if confirmation.customer_email:
		doc.customer_email = confirmation.customer_email
	return doc


@frappe.whitelist()
def retry_approval_steps(name: str):
	"""For staff, once the reason in Approval Problem is put right."""
	doc = frappe.get_doc("Construction Change Order", name)
	doc.check_permission("write")
	if doc.status != APPROVED:
		frappe.throw(_("{0} is {1}, so there is nothing to retry.").format(name, doc.status))
	doc.run_approval_steps()
	return doc.approval_problem
