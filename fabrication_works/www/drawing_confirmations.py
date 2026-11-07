import frappe

from fabrication_works.portal import my_change_orders, my_confirmations

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/drawing-confirmations"
		raise frappe.Redirect(302)
	context.confirmations = my_confirmations()
	context.change_orders = my_change_orders()
	context.title = "Drawing confirmations"
