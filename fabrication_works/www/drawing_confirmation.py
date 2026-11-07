import frappe
from frappe import _

from fabrication_works.fabrication_works.doctype.drawing_confirmation.drawing_confirmation import SENT
from fabrication_works.portal import change_orders_for, get_confirmation

no_cache = 1


def get_context(context):
	name = frappe.form_dict.name
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = f"/login?redirect-to=/drawing-confirmation/{name}"
		raise frappe.Redirect(302)
	try:
		context.doc = get_confirmation(name)
	except frappe.PermissionError:
		context.doc = None
		context.refused = _("This drawing confirmation is not available to you. Check you are signed in with the email address it was sent to.")
		context.title = _("Not available")
		return
	settings = frappe.get_cached_doc("Drawing Confirmation Settings")
	context.introduction = (settings.introduction or "").replace("{company}", frappe.utils.escape_html(context.doc.company or ""))
	context.closing = settings.closing or ""
	context.can_respond = context.doc.status == SENT
	context.respond_url = "/api/method/fabrication_works.portal.respond"
	context.change_orders = change_orders_for(context.doc.sales_order)
	context.title = _("Drawing confirmation")
