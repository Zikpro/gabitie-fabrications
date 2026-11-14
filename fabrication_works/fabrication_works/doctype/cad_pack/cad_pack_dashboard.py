from frappe import _


def get_data():
	"""Connections on a CAD Pack: the confirmation sent for it and the Change Orders raised against it."""
	return {
		"fieldname": "cad_pack",
		"transactions": [{"label": _("Sign-off and changes"), "items": ["Drawing Confirmation", "Construction Change Order"]}],
	}
