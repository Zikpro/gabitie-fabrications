"""B202: an attribute removed from a declaration never leaves the site on its own. Every field this app declares,
in the fixtures or in code, must match the site's Custom Field row on the attributes that change behaviour."""

import json
import os
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from fabrication_works import setup
from fabrication_works.tests.helpers import ensure_world

KEYS = ("fieldtype", "options", "fetch_from", "fetch_if_empty", "depends_on", "default", "read_only", "hidden", "reqd", "allow_on_submit", "link_filters")


def normal(value):
	return value or None


def declared():
	with open(os.path.join(os.path.dirname(setup.__file__), "fixtures", "custom_field.json")) as handle:
		fields = {(row["dt"], row["fieldname"]): row for row in json.load(handle)}
	captured = {}
	with patch.object(setup, "create_custom_fields", lambda spec, update=True: captured.update(spec)):
		setup.add_site_dependent_fields()
	for doctype, rows in captured.items():
		for row in rows:
			fields[(doctype, row["fieldname"])] = row
	return fields


class TestCustomFieldsFollowTheirDeclaration(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_world()

	def test_every_declared_field_matches_the_site(self):
		fields = declared()
		self.assertGreater(len(fields), 25, "the declarations were not all read")
		differences = []
		for (doctype, fieldname), row in fields.items():
			site = frappe.db.get_value("Custom Field", {"dt": doctype, "fieldname": fieldname}, list(KEYS), as_dict=True)
			if not site:
				differences.append(f"{doctype}.{fieldname}: missing on the site")
				continue
			for key in KEYS:
				if normal(row.get(key)) != normal(site.get(key)) and not (key in ("read_only", "hidden", "reqd", "allow_on_submit", "fetch_if_empty") and not row.get(key) and not site.get(key)):
					differences.append(f"{doctype}.{fieldname}.{key}: declared {row.get(key)!r}, site {site.get(key)!r}")
		self.assertEqual(differences, [])
