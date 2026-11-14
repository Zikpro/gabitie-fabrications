# Copyright (c) 2026, Zikpro Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_url, nowdate

SIGN_OFF = "Customer drawings + sign-off"
DRAFT, SENT, APPROVED, CHANGES, CANCELLED = (
	"Draft",
	"Sent to customer",
	"Approved",
	"Changes requested",
	"Cancelled",
)


class DrawingConfirmation(Document):
	def before_insert(self):
		# An amended copy carries everything; the customer's response belongs to the old version.
		self.customer_notes = self.agreed_by = self.signature = self.date_signed = None
		for row in self.get("checklist") or []:
			row.confirmed = 0

	def validate(self):
		if self.docstatus == 0:
			self.status = DRAFT
		self.check_pack()
		other = frappe.db.get_value(
			"Drawing Confirmation", {"cad_pack": self.cad_pack, "docstatus": ("<", 2), "name": ("!=", self.name)}
		)
		if other:
			frappe.throw(_("CAD Pack {0} already has Drawing Confirmation {1}.").format(self.cad_pack, other))

	def check_pack(self):
		pack = frappe.db.get_value(
			"CAD Pack", self.cad_pack, ["works_order_no", "sales_order", "drawing_requirement"], as_dict=True
		)
		if pack.sales_order != self.sales_order:
			frappe.throw(_("CAD Pack {0} belongs to Sales Order {1}, not {2}.").format(self.cad_pack, pack.sales_order, self.sales_order))
		if pack.drawing_requirement != SIGN_OFF:
			frappe.throw(
				_("CAD Pack {0} has drawing requirement {1}. A Drawing Confirmation is only for {2}.").format(
					self.cad_pack, pack.drawing_requirement or _("not set"), SIGN_OFF
				)
			)
		self.works_order_no = pack.works_order_no
		self.customer_name = frappe.db.get_value("Customer", self.customer, "customer_name")

	def before_submit(self):
		missing = []
		if not self.drawings_pdf:
			missing.append(_("the CAD Drawings PDF"))
		if not self.customer_email:
			missing.append(_("the Customer Email"))
		if not self.get("checklist"):
			missing.append(_("the Checklist"))
		if missing:
			frappe.throw(_("Add {0} before sending this to the customer.").format(", ".join(missing)))
		if frappe.db.get_value("CAD Pack", self.cad_pack, "docstatus") != 1:
			frappe.throw(_("Submit CAD Pack {0} before sending this to the customer.").format(self.cad_pack))
		self.status = SENT

	def on_submit(self):
		grant_portal_access(self.customer_email)
		self.send_email()
		update_order(self.sales_order, SENT, None)

	def before_cancel(self):
		# Found on the copy: a signed sign-off could be cancelled by hand, clearing Approved from the order.
		if self.status == APPROVED and not self.flags.replacing:
			frappe.throw(
				_("{0} is signed by the customer. To change the drawings now, raise a Change Order: approving it creates the new CAD Pack and confirmation.").format(self.name)
			)
		self.status = CANCELLED
		# An approved Change Order records the confirmation it led to; that must not block revising it.
		self.ignore_linked_doctypes = ("Construction Change Order",)

	def on_cancel(self):
		update_order(self.sales_order, None, None)

	def send_email(self):
		settings = frappe.get_cached_doc("Drawing Confirmation Settings")
		link = get_url(f"/drawing-confirmation/{self.name}")
		subject = (settings.email_subject or _("Drawing confirmation for {name}")).replace("{name}", self.works_order_no)
		message = (settings.email_message or "") + "<p><a href='{0}'>{1}</a></p>".format(link, _("View and respond to your drawing confirmation"))
		frappe.sendmail(
			recipients=[self.customer_email],
			subject=subject,
			message=message,
			reference_doctype=self.doctype,
			reference_name=self.name,
		)


def grant_portal_access(email):
	"""A website user with no roles, so the standard API opens nothing.

	Not added to the Customer's portal users: ERPNext gives everyone in that table the Customer role.
	Access comes only from the address the confirmation was sent to (fabrication_works.portal).
	"""
	if frappe.db.exists("User", email):
		return
	frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": email.split("@")[0],
			"user_type": "Website User",
			"send_welcome_email": 0,
		}
	).insert(ignore_permissions=True)


def update_order(sales_order, status, date_signed):
	"""Deliberate lifecycle write: these two read-only fields only mirror the confirmation."""
	frappe.db.set_value(
		"Sales Order",
		sales_order,
		{"drawing_confirmation_status": status, "drawing_confirmation_date_signed": date_signed},
		update_modified=False,
	)


def record_response(doc, approved, confirmed_rows, notes, agreed_by, signature):
	doc.customer_notes = notes
	doc.flags.ignore_permissions = True
	for row in doc.checklist:
		row.confirmed = 1 if row.name in confirmed_rows else 0
	if approved:
		doc.status, doc.agreed_by, doc.signature, doc.date_signed = APPROVED, agreed_by, signature, nowdate()
	else:
		doc.status, doc.agreed_by, doc.signature, doc.date_signed = CHANGES, None, None, None
	doc.save(ignore_permissions=True)
	update_order(doc.sales_order, doc.status, doc.date_signed)
	doc.add_comment("Info", _("{0} by {1}").format(doc.status, frappe.session.user))


@frappe.whitelist()
def make_from_order(source_name: str):
	"""A new, unsaved Drawing Confirmation for the order's live CAD Pack, carrying the template checklist."""
	order = frappe.get_doc("Sales Order", source_name)
	order.check_permission("read")
	frappe.has_permission("Drawing Confirmation", "create", throw=True)
	pack_name = frappe.db.get_value("CAD Pack", {"sales_order": order.name, "docstatus": ("<", 2)})
	if not pack_name:
		frappe.throw(_("Sales Order {0} has no CAD Pack yet. Create that first.").format(order.name))
	requirement = frappe.db.get_value("CAD Pack", pack_name, "drawing_requirement")
	if requirement != SIGN_OFF:
		frappe.throw(
			_("CAD Pack {0} has drawing requirement {1}, so no Drawing Confirmation is needed.").format(
				pack_name, requirement or _("not set")
			)
		)
	doc = frappe.new_doc("Drawing Confirmation")
	doc.update(
		{
			"sales_order": order.name,
			"cad_pack": pack_name,
			"company": order.company,
			"customer": order.customer,
			"customer_name": order.customer_name,
			"customer_email": order.get("contact_email") or frappe.db.get_value("Customer", order.customer, "email_id"),
			"works_order_no": frappe.db.get_value("CAD Pack", pack_name, "works_order_no"),
		}
	)
	for row in frappe.get_cached_doc("Drawing Confirmation Settings").points:
		doc.append("checklist", {"point": row.point})
	return doc


@frappe.whitelist()
def revise(name: str):
	"""P2: cancel the confirmation and CAD Pack in the right order, and amend both. Returns the new confirmation."""
	current = frappe.get_doc("Drawing Confirmation", name)
	current.check_permission("cancel")
	current.check_permission("amend")
	frappe.has_permission("CAD Pack", "cancel", throw=True)
	frappe.has_permission("CAD Pack", "amend", throw=True)
	if current.status != CHANGES:
		frappe.throw(_("Only a confirmation with changes requested can be revised. {0} is {1}.").format(name, current.status))
	from fabrication_works.fabrication_works.doctype.construction_change_order.construction_change_order import open_change_for

	# Same lock as a Change Order raised from this confirmation takes, so the two cannot interleave (B195).
	frappe.db.get_value("Drawing Confirmation", name, "status", for_update=True)
	change = open_change_for(name)
	if change:
		frappe.throw(
			_("Change Order {0} records these changes. Approving it creates the new CAD Pack and confirmation, so Revise is not needed.").format(change)
		)
	return revise_confirmation(current).name


def revise_confirmation(current):
	pack = frappe.get_doc("CAD Pack", current.cad_pack)
	# A Change Order replaces even a signed confirmation; staff cannot cancel one by hand.
	current.flags.replacing = True
	current.cancel()
	pack.cancel()

	new_pack = frappe.copy_doc(pack)
	new_pack.docstatus = 0
	new_pack.amended_from = pack.name
	new_pack.insert()

	new = frappe.copy_doc(current)
	new.docstatus = 0
	new.amended_from = current.name
	new.cad_pack = new_pack.name
	new.drawings_pdf = None
	for row in new.checklist:
		row.confirmed = 0
	new.insert()
	return new
