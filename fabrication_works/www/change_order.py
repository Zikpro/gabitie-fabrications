import frappe
from frappe import _

from fabrication_works.fabrication_works.doctype.drawing_confirmation.drawing_confirmation import SENT
from fabrication_works.portal import get_change_order

no_cache = 1


def get_context(context):
	name = frappe.form_dict.name
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = f"/login?redirect-to=/change-order/{name}"
		raise frappe.Redirect(302)
	try:
		context.doc = get_change_order(name)
	except frappe.PermissionError:
		context.doc = None
		context.refused = _("This change order is not available to you. Check you are signed in with the email address it was sent to.")
		context.title = _("Not available")
		return
	context.can_respond = context.doc.status == SENT
	context.respond_url = "/api/method/fabrication_works.portal.respond_change_order"
	context.money = lambda value: frappe.utils.fmt_money(value or 0, 2, context.doc.currency)
	context.title = _("Change order")
