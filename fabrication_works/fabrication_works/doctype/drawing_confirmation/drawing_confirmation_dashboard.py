from frappe import _


def get_data():
	"""Connections on a Drawing Confirmation: Change Orders raised from it (EN 1090 route)."""
	return {
		"fieldname": "drawing_confirmation",
		"transactions": [{"label": _("Changes"), "items": ["Construction Change Order"]}],
	}
