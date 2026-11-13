"""Kamran 5 Nov 2026: all role permissions and access are set from the front end, none in the app."""

import glob
import json
import os
import re

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe import scrub


def app_path(*parts):
	return frappe.get_app_path("fabrication_works", *parts)


class TestSiteConfiguration(FrappeTestCase):
	def test_only_custom_fields_and_property_setters_are_fixtures(self):
		names = {os.path.basename(p) for p in glob.glob(app_path("fixtures", "*"))}
		self.assertEqual(names, {"custom_field.json", "property_setter.json"})

	def test_fixture_files_are_named_as_frappe_looks_for_them(self):
		for entry in frappe.get_hooks("fixtures", app_name="fabrication_works"):
			self.assertTrue(os.path.exists(app_path("fixtures", scrub(entry["dt"]) + ".json")), entry["dt"])

	def test_every_fixture_row_is_this_apps_module(self):
		for name in ("custom_field.json", "property_setter.json"):
			with open(app_path("fixtures", name)) as handle:
				for row in json.load(handle):
					self.assertEqual(row["module"], "Fabrication Works", row["name"])

	def test_doctypes_grant_only_system_manager(self):
		for path in glob.glob(app_path("fabrication_works", "doctype", "*", "*.json")):
			with open(path) as handle:
				doc = json.load(handle)
			self.assertEqual({p["role"] for p in doc.get("permissions", [])} - {"System Manager"}, set(), path)

	def test_code_never_checks_a_role_name(self):
		for path in glob.glob(app_path("**", "*.py"), recursive=True):
			if os.sep + "tests" + os.sep in path:
				continue
			with open(path) as handle:
				text = handle.read()
			self.assertIsNone(re.search(r"only_for|has_role|get_roles", text), path)

	def test_no_client_name_in_identifiers(self):
		for path in glob.glob(app_path("**", "*"), recursive=True):
			if os.path.isfile(path) and not path.endswith((".pyc",)) and "fixtures" not in path:
				with open(path, errors="ignore") as handle:
					self.assertNotIn("gab" + "itie", handle.read().lower(), path)

	def test_tprod_tab_shows_and_only_its_old_finish_is_hidden(self):
		# Jodie 13 Nov 2026: TPROD stays in use until the production app goes live.
		with open(app_path("fixtures", "property_setter.json")) as handle:
			rows = json.load(handle)
		self.assertEqual([(r["field_name"], r["property"], r["value"]) for r in rows], [("custom_finish", "hidden", "1")])

	def test_the_patch_shows_tprod_again_on_a_site_that_hid_it(self):
		from fabrication_works.patches import show_tprod_hide_old_finish

		self.assertTrue(frappe.get_meta("Sales Order").has_field("custom_tprod"), "the test site needs the TPROD tab")
		frappe.make_property_setter(
			{"doctype": "Sales Order", "fieldname": "custom_tprod", "property": "hidden", "value": "1", "property_type": "Check"},
			validate_fields_for_doctype=False,
		)
		show_tprod_hide_old_finish.execute()
		show_tprod_hide_old_finish.execute()
		self.assertFalse(frappe.db.exists("Property Setter", "Sales Order-custom_tprod-hidden"))
		self.assertFalse(frappe.get_meta("Sales Order").get_field("custom_tprod").hidden)
		self.assertTrue(frappe.get_meta("Sales Order").get_field("custom_finish").hidden)
