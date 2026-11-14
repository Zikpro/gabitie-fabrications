"""What a customer can see and do in the portal. Each entry point checks ownership itself; portal users hold no roles."""

import base64
import json

import frappe
from frappe import _

from fabrication_works.fabrication_works.doctype.construction_change_order.construction_change_order import (
	record_response as record_change_response,
)
from fabrication_works.fabrication_works.doctype.drawing_confirmation.drawing_confirmation import (
	SENT,
	record_response,
)

MAX_SIGNATURE_BYTES = 500_000
SIGNATURE_PREFIX = "data:image/png;base64,"


def my_email():
	return None if frappe.session.user == "Guest" else frappe.session.user.lower()


def my_confirmations():
	"""Only what was sent to the address this person signed in with."""
	email = my_email()
	if not email:
		return []
	return frappe.get_all(
		"Drawing Confirmation",
		filters={"customer_email": email, "docstatus": 1},
		fields=["name", "works_order_no", "sales_order", "status", "confirmation_date"],
		order_by="creation desc",
	)


def get_confirmation(name, lock=False):
	"""The document, if this user may see it. The same refusal for "not yours" and "no such record".

	lock=True holds the row until this request ends, so a second answer sent at the same moment waits and then
	reads the first one's status, instead of failing on the timestamp check with a message a customer cannot use."""
	sent_to = frappe.db.get_value("Drawing Confirmation", {"name": name, "docstatus": 1}, "customer_email", for_update=lock)
	email = my_email()
	if not email or not sent_to or sent_to.strip().lower() != email:
		raise frappe.PermissionError(_("This drawing confirmation is not available to you."))
	return frappe.get_doc("Drawing Confirmation", name)


def get_change_order(name, lock=False):
	sent_to = frappe.db.get_value("Construction Change Order", {"name": name, "docstatus": 1}, "customer_email", for_update=lock)
	email = my_email()
	if not email or not sent_to or sent_to.strip().lower() != email:
		raise frappe.PermissionError(_("This change order is not available to you."))
	return frappe.get_doc("Construction Change Order", name)


def my_change_orders():
	email = my_email()
	if not email:
		return []
	return frappe.get_all(
		"Construction Change Order",
		filters={"customer_email": email, "docstatus": 1},
		fields=["name", "works_order_no", "sales_order", "status", "change_form_date", "price_change", "currency"],
		order_by="creation desc",
	)


def change_orders_for(sales_order):
	return [row for row in my_change_orders() if row.sales_order == sales_order]


def clean_signature(signature):
	if not signature or not signature.startswith(SIGNATURE_PREFIX):
		frappe.throw(_("Please sign in the signature box before approving."))
	payload = signature[len(SIGNATURE_PREFIX) :]
	if len(payload) > MAX_SIGNATURE_BYTES:
		frappe.throw(_("The signature is too large. Please clear it and sign again."))
	try:
		base64.b64decode(payload, validate=True)
	except ValueError:
		frappe.throw(_("The signature could not be read. Please clear it and sign again."))
	return signature


@frappe.whitelist(methods=["POST"])
def respond(name: str, action: str, confirmed: str | list | None = None, notes: str | None = None, agreed_by: str | None = None, signature: str | None = None):
	doc = get_confirmation(name, lock=True)
	if doc.status != SENT:
		frappe.throw(_("A response has already been recorded for this confirmation: {0}.").format(doc.status))
	rows = json.loads(confirmed) if isinstance(confirmed, str) and confirmed else (confirmed or [])
	known = {row.name for row in doc.checklist}
	rows = {row for row in rows if row in known}
	notes = (notes or "").strip()
	agreed_by = (agreed_by or "").strip()

	if action == "approve":
		if rows != known:
			frappe.throw(_("Please tick every point before approving. {0} of {1} are ticked.").format(len(rows), len(known)))
		if not agreed_by:
			frappe.throw(_("Please enter your name in Agreed by before approving."))
		record_response(doc, True, rows, notes, agreed_by, clean_signature(signature))
	elif action == "changes":
		if not notes:
			frappe.throw(_("Please add a note saying what needs to change."))
		record_response(doc, False, rows, notes, None, None)
	else:
		frappe.throw(_("Unknown response: {0}.").format(action))
	return doc.status


@frappe.whitelist()
def download_drawings(name: str):
	"""Portal users have no File access, so the drawings of their own confirmation are served here."""
	doc = get_confirmation(name)
	if not doc.drawings_pdf:
		frappe.throw(_("No drawings are attached to this confirmation."))
	file_doc = frappe.get_doc("File", {"file_url": doc.drawings_pdf, "attached_to_name": doc.name, "attached_to_doctype": doc.doctype})
	frappe.response.filename = file_doc.file_name
	frappe.response.filecontent = file_doc.get_content()
	frappe.response.type = "download"


@frappe.whitelist(methods=["POST"])
def respond_change_order(name: str, action: str, notes: str | None = None, agreed_by: str | None = None, signature: str | None = None, confirmed: str | None = None):
	doc = get_change_order(name, lock=True)
	if doc.status != SENT:
		frappe.throw(_("A response has already been recorded for this change order: {0}.").format(doc.status))
	notes = (notes or "").strip()
	agreed_by = (agreed_by or "").strip()
	if action == "approve":
		if not agreed_by:
			frappe.throw(_("Please enter your name in Agreed by before approving."))
		record_change_response(doc, True, notes, agreed_by, clean_signature(signature))
	elif action == "changes":
		if not notes:
			frappe.throw(_("Please add a note saying what needs to change."))
		record_change_response(doc, False, notes, None, None)
	else:
		frappe.throw(_("Unknown response: {0}.").format(action))
	return doc.status


@frappe.whitelist()
def download_change_document(name: str, row: str):
	doc = get_change_order(name)
	entry = next((item for item in doc.supporting_documents if item.name == row), None)
	if not entry or not entry.attachment:
		frappe.throw(_("That document is not attached to this change order."))
	file_doc = frappe.get_doc("File", {"file_url": entry.attachment, "attached_to_name": doc.name, "attached_to_doctype": doc.doctype})
	frappe.response.filename = file_doc.file_name
	frappe.response.filecontent = file_doc.get_content()
	frappe.response.type = "download"


def hide_frappe_cloud_login(context):
	"""JV-5 (Jodie 14 Nov 2026): customers and staff sign in with their own email and password, so the
	sign-in page does not offer "Login with Frappe Cloud", which Frappe adds on every Frappe Cloud site."""
	if context.get("login_with_frappe_cloud_url"):
		return {"login_with_frappe_cloud_url": None}

