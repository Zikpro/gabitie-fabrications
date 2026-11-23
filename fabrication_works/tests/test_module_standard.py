# Copyright (c) 2026, Zikpro Ltd and contributors
# For license information, please see LICENSE

"""The module completion standard, enforced.

Copy this file into any Frappe app as <app>/tests/test_module_standard.py and set
APP and PREFIX below. It checks the things that are otherwise noticed by a person
looking at a screen, and it runs in a couple of seconds.

Every check here exists because something shipped broken and nothing failed. The
comment above each one says what it was.
"""

import ast
import glob
import json
import os
import re

import frappe
from frappe.tests.utils import FrappeTestCase

# ---------------------------------------------------------------------------
APP = "fabrication_works"
PREFIX = ""
# Actions a user triggers from a button. Derived where possible; list only the
# ones that cannot be derived.
# ---------------------------------------------------------------------------


def app_path() -> str:
	return frappe.get_app_path(APP)


def doctype_files() -> list[str]:
	return [
		path
		for path in glob.glob(os.path.join(app_path(), "*", "doctype", "*", "*.json"))
		if os.path.basename(path)[:-5] == os.path.basename(os.path.dirname(path))
	]



def client_script_for(doctype: str, path: str) -> str | None:
	"""Where this doctype's client script actually lives, or None.

	Two valid Frappe placements: beside the doctype JSON, or anywhere in the app
	wired up through `doctype_js` in hooks.py. Checking only the first reported
	every doctype in an app that uses the hooks mapping as having no script.
	"""
	candidates = []
	folder = os.path.dirname(path)
	beside = os.path.join(folder, os.path.basename(folder) + ".js")
	if os.path.exists(beside):
		candidates.append(beside)

	hooked = frappe.get_hooks("doctype_js", app_name=APP) or {}
	entry = hooked.get(doctype)
	if isinstance(entry, list):
		entry = entry[0] if entry else None
	if entry:
		relative = entry.split("/assets/" + APP + "/", 1)[-1].lstrip("/")
		mapped = os.path.join(app_path(), relative)
		if os.path.exists(mapped):
			candidates.append(mapped)

	# Both placements can coexist: Frappe auto-loads the file beside the doctype
	# AND the doctype_js entry, so an app may deliberately leave the auto-loaded
	# one empty to avoid registering the same button twice. Prefer whichever
	# file actually binds.
	for candidate in candidates:
		if binds_to(candidate, doctype):
			return candidate
	return candidates[0] if candidates else None


def binds_to(js_path: str, doctype: str) -> bool:
	"""Frappe accepts either quote style; matching only one reported three
	correctly-bound scripts as bound to the wrong doctype."""
	source = open(js_path, encoding="utf-8").read()
	return (
		f'frappe.ui.form.on("{doctype}"' in source
		or f"frappe.ui.form.on('{doctype}'" in source
		or f"frappe.ui.form.on(`{doctype}`" in source
	)


def definitions(parents_only=True):
	for path in doctype_files():
		doc = json.load(open(path))
		if doc.get("doctype") != "DocType":
			continue
		if parents_only and doc.get("istable"):
			continue
		yield path, doc




# Read-only fields whose writer genuinely lives outside this app's source tree.
# Each needs a reason; a field is not added here because it is inconvenient.
_WRITTEN_ELSEWHERE = {
	# ("Some DocType", "some_field"),
}


def _set_dynamically(fieldname: str, source: str) -> bool:
	"""True if an f-string setattr could produce this fieldname.

	`setattr(self, f"ze_s3_cat{n}", ...)` writes ze_s3_cat1..15; a literal
	search for the fieldname finds nothing.
	"""
	for literal in re.findall(r'setattr\(\s*\w+\s*,\s*f["\']([^"\']*)["\']', source):
		pattern = "^" + "".join(
			".*" if part.startswith("{") else re.escape(part)
			for part in re.split(r"(\{[^}]*\})", literal)
			if part
		) + "$"
		if re.match(pattern, fieldname):
			return True
	return False


def _inherits_a_foreign_controller(path: str) -> bool:
	"""True if this doctype's controller extends a class from another app.

	Estimation extends ERPNext's SellingController, and so inherits ~30 read-only
	fields -- base_total, total_qty, rounded_total -- that ERPNext's own
	calculate_taxes_and_totals populates on every save. This file only ever reads
	THIS app's source, so it saw no writer and called them dead. They are not:
	checked against real records on 29 Aug 2026, base_total and total_qty are
	populated on every Estimation in the database.

	The base class is the writer. Where a doctype has one, its read-only fields
	are out of this check's jurisdiction.
	"""
	controller = path[:-5] + ".py"
	if not os.path.exists(controller):
		return False
	try:
		tree = ast.parse(open(controller).read())
	except SyntaxError:
		return False
	for node in ast.walk(tree):
		if isinstance(node, ast.ClassDef):
			for base in node.bases:
				name = base.attr if isinstance(base, ast.Attribute) else getattr(base, "id", "")
				if name and name != "Document":
					return True
	return False



def _parent_inherits(child_doctype: str) -> bool:
	"""True if a child table hangs off a doctype with a foreign controller.

	Estimation Item has no controller of its own; its ~22 read-only fields are
	written by ERPNext's calculation running on the PARENT. Exempting the parent
	and not its rows left the same false positive one level down.
	"""
	for path in doctype_files():
		with open(path) as fh:
			doc = json.load(fh)
		for field in doc.get("fields", []):
			if field.get("fieldtype") in ("Table", "Table MultiSelect") \
					and field.get("options") == child_doctype:
				if _inherits_a_foreign_controller(path):
					return True
	return False


def source_of(path: str) -> str:
	controller = path[:-5] + ".py"
	return open(controller).read() if os.path.exists(controller) else ""


def methods_of(source: str) -> set:
	try:
		tree = ast.parse(source)
	except SyntaxError:
		return set()
	return {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}


def whitelisted_methods(source: str) -> set:
	try:
		tree = ast.parse(source)
	except SyntaxError:
		return set()
	found = set()
	for node in ast.walk(tree):
		if not isinstance(node, ast.ClassDef):
			continue
		for fn in node.body:
			if not isinstance(fn, ast.FunctionDef):
				continue
			for d in fn.decorator_list:
				attr = getattr(d, "attr", None) or getattr(getattr(d, "func", None), "attr", None)
				if attr == "whitelist":
					found.add(fn.name)
	return found


# ===========================================================================
class TestReachability(FrappeTestCase):
	"""269 tests once passed on an app where no action could be run at all.

	Tests call document methods in Python. A browser goes through
	run_doc_method, which refuses anything not whitelisted, and needs a button
	to press in the first place. Neither is exercised by a server-side test.
	"""

	def test_every_whitelisted_action_has_a_button(self):
		"""Derived, not listed. A hand-written list of doctypes to check passed
		while four others had no buttons, because I only checked what I
		remembered to type."""
		missing = []
		for path, doc in definitions():
			actions = whitelisted_methods(source_of(path)) - {"get_context"}
			if not actions:
				continue
			if not client_script_for(doc["name"], path):
				missing.append((doc["name"], sorted(actions)))
		self.assertEqual(missing, [], f"whitelisted methods nobody can run: {missing}")

	def test_each_client_script_binds_to_its_own_doctype(self):
		"""A wrong name loads and never fires — indistinguishable from absent."""
		wrong = []
		for path, doc in definitions():
			js = client_script_for(doc["name"], path)
			if js and not binds_to(js, doc["name"]):
				wrong.append(doc["name"])
		self.assertEqual(wrong, [], f"client scripts bound to the wrong doctype: {wrong}")

	def test_no_button_is_added_to_a_table_row(self):
		"""A child-table doctype has no form of its own: Desk shows no toolbar
		for a row, so a button added there can never be pressed. ZikEco's
		"Render Bow-Tie" sat on PHA Finding that way, behind a green suite."""
		children = {doc["name"] for _path, doc in definitions(parents_only=False) if doc.get("istable")}
		# definitions() skips child tables by default; the first version of
		# this check used it and passed with the PHA Finding button present.
		dead = []
		for js in glob.glob(os.path.join(app_path(), "**", "*.js"), recursive=True):
			if "node_modules" in js or os.sep + "dist" + os.sep in js:
				continue
			source = open(js, encoding="utf-8", errors="ignore").read()
			for match in re.finditer(r"frappe\.ui\.form\.on\(\s*[\"']([^\"']+)[\"']\s*,\s*\{", source):
				if match.group(1) not in children:
					continue
				depth, i = 1, match.end()
				while i < len(source) and depth:
					depth += {"{": 1, "}": -1}.get(source[i], 0)
					i += 1
				if "add_custom_button" in source[match.end():i]:
					dead.append(f"{match.group(1)} ({os.path.relpath(js, app_path())})")
		self.assertEqual(dead, [], f"buttons on child tables, unreachable: {dead}")


class TestLifecycle(FrappeTestCase):
	def test_a_submit_that_creates_something_can_undo_it(self):
		"""Otherwise the ledger keeps entries for a document that no longer
		stands, and somebody is chased for them."""
		orphans = []
		for path, doc in definitions():
			if not doc.get("is_submittable"):
				continue
			source = source_of(path)
			names = methods_of(source)
			if "on_submit" not in names:
				continue
			creates = any(
				m in source
				for m in ('"Journal Entry"', '"Sales Invoice"', '"Payment Entry"',
				          "record_service(", ".insert()", ".submit()")
			)
			if creates and "on_cancel" not in names:
				orphans.append(doc["name"])
		self.assertEqual(orphans, [], f"cancel would strand records: {orphans}")

	def test_every_submittable_can_be_amended(self):
		missing = [
			doc["name"] for _p, doc in definitions()
			if doc.get("is_submittable")
			and not any(f["fieldname"] == "amended_from" for f in doc["fields"])
		]
		self.assertEqual(missing, [], f"no amended_from: {missing}")


class TestLayout(FrappeTestCase):
	def test_connections_live_in_a_connections_tab(self):
		"""Without one the dashboard renders at the foot of the first tab,
		which is not where anybody in Frappe or ERPNext looks."""
		wrong = []
		for _p, doc in definitions():
			if not doc.get("links"):
				continue
			tab = next((f for f in doc["fields"] if f["fieldname"] == "connections_tab"), None)
			if not tab or not tab.get("show_dashboard"):
				wrong.append(doc["name"])
		self.assertEqual(wrong, [], f"connections in the wrong place: {wrong}")

	def test_the_connections_tab_is_last(self):
		wrong = []
		for _p, doc in definitions():
			order = doc.get("field_order") or [f["fieldname"] for f in doc["fields"]]
			if "connections_tab" not in order:
				continue
			after = [n for n in order[order.index("connections_tab") + 1:] if n != "amended_from"]
			if after:
				wrong.append((doc["name"], after[:3]))
		self.assertEqual(wrong, [], f"fields after the connections tab: {wrong}")

	def test_naming_never_asks_a_user_to_invent_a_key(self):
		"""Prompt puts a dialog in front of somebody asking them to type a
		primary key; hash gives a name nobody can refer to."""
		bad = [
			(doc["name"], doc.get("autoname"))
			for _p, doc in definitions()
			if doc.get("autoname") in ("Prompt", "hash")
		]
		self.assertEqual(bad, [], f"unusable naming: {bad}")

	def test_naming_series_are_consistent(self):
		"""Four separate ways a series goes wrong, none of which fails loudly.

		A default that does not match the options means new documents quietly
		take whichever series is first. A naming_rule that disagrees with
		autoname confuses the naming settings UI and anyone reading the JSON.
		A prefix shared between two doctypes shares the counter, so the numbers
		interleave and a reference identifies neither.
		"""
		problems, prefixes = [], {}
		for _p, doc in definitions():
			series_field = next(
				(f for f in doc["fields"] if f["fieldname"] == "naming_series"), None
			)
			autoname = doc.get("autoname") or ""

			if series_field:
				options = [o for o in (series_field.get("options") or "").split("\n") if o]
				default = series_field.get("default")
				if default and options and default not in options:
					problems.append((doc["name"], "default is not one of the options"))
				if not autoname.startswith("naming_series"):
					problems.append((doc["name"], "has a series field but does not use it"))
				if doc.get("naming_rule") not in (None, "", 'By "Naming Series" field'):
					problems.append((doc["name"], f"naming_rule says {doc.get('naming_rule')!r}"))
				for option in options:
					prefixes.setdefault(option.split(".")[0], []).append(doc["name"])

			elif autoname.startswith("naming_series"):
				problems.append((doc["name"], "uses a series it does not define"))
			elif autoname.startswith("field:") and doc.get("naming_rule") not in (None, "", "By fieldname"):
				problems.append((doc["name"], "naming_rule does not match field: autoname"))
			# frappe/core/doctype/doctype/doctype.py:458 (patch_old_naming_expressions)
			# FORCES naming_rule to "Expression (old style)" whenever autoname
			# starts with "format:", and only rewrites it to "Expression" when
			# it does not. Requiring "Expression" here was backwards and
			# reported 64 correctly-declared doctypes as broken.
			elif autoname.startswith("format:") and doc.get("naming_rule") not in (
				None, "", "Expression (old style)"
			):
				problems.append((doc["name"], "naming_rule does not match format: autoname"))

		for prefix, owners in prefixes.items():
			if len(set(owners)) > 1:
				problems.append((prefix, f"series prefix shared by {sorted(set(owners))}"))

		self.assertEqual(problems, [], f"naming series problems: {problems}")

	def test_no_document_name_can_contain_a_slash(self):
		"""It lands in every URL that refers to the record."""
		risky = [
			(doc["name"], doc.get("autoname"))
			for _p, doc in definitions()
			if (doc.get("autoname") or "").startswith("format:")
			and "/" in doc["autoname"]
		]
		self.assertEqual(risky, [], f"slash in the name: {risky}")


class TestRenderedArtefacts(FrappeTestCase):
	"""Two ways a thing can be present in the source and absent on screen.

	Both were found on Daily Site Report on 30 August 2026, and neither raised
	anything anywhere: the form simply had no tabs, and the print format simply
	produced an empty page.
	"""

	def test_no_tab_break_opens_an_empty_tab(self):
		"""A Tab Break with no fields after it renders a tab that shows nothing.

		Frappe builds tabs by walking field_order and opening one at each Tab
		Break. Three Tab Breaks appended to the END of field_order -- which is
		where a scripted edit lands them -- open three empty tabs, so the form
		falls back to one long scroll and the tabs vanish entirely. Nothing warns
		you: every field is still present, just not where it was put.

		A Connections tab is exempt. It is deliberately empty of fields because
		its content is the link dashboard.
		"""
		checked = 0
		for _path, defn in definitions():
			meta = frappe.get_meta(defn["name"])
			fields = meta.fields
			for i, f in enumerate(fields):
				if f.fieldtype != "Tab Break" or f.get("show_dashboard"):
					continue
				checked += 1
				rest = fields[i + 1:]
				upto = next((j for j, g in enumerate(rest)
				             if g.fieldtype == "Tab Break"), len(rest))
				content = [g for g in rest[:upto]
				           if g.fieldtype not in ("Section Break", "Column Break")]
				self.assertTrue(
					content,
					f"{defn['name']}: tab {f.label or f.fieldname!r} has no fields "
					f"after it, so it renders as an empty tab. Move the Tab Break "
					f"to the START of the block it is meant to open.")
		self.assertGreater(checked, 0, "no Tab Break was checked: CAD Pack has tabs")  # B208: a loop over nothing passes

	def test_standard_print_formats_can_find_their_own_html(self):
		"""A print format whose folder does not scrub-match its name prints blank.

		frappe.scrub lowercases and turns both spaces AND hyphens into
		underscores, so "Daily Site Report - Survey" wants a folder named
		daily_site_report___survey -- three underscores. Named with a hyphen and
		foldered the obvious way, the record loads, appears in the print menu,
		and renders zero characters.
		"""
		ours = {defn["name"] for _p, defn in definitions(parents_only=False)}
		checked = 0
		for name, doc_type in frappe.get_all(
			"Print Format", {"standard": "Yes"}, ["name", "doc_type"], as_list=True
		):
			if doc_type not in ours:
				continue
			slug = frappe.scrub(name)
			checked += 1
			found = glob.glob(os.path.join(
				app_path(), "*", "print_format", slug, slug + ".html"))
			self.assertTrue(
				found,
				f"Print Format {name!r} (on {doc_type}) has no "
				f"print_format/{slug}/{slug}.html in the app. It will render an "
				f"empty page. Note frappe.scrub turns a hyphen into an underscore.")
		# the app ships five standard print formats (three CAD Pack, Drawing Confirmation, Change Order)
		self.assertGreaterEqual(checked, 5, "the app's own print formats were not found")  # B208: a loop over nothing passes


class TestSchemaIntegrity(FrappeTestCase):
	def test_links_tables_and_dynamic_links_resolve(self):
		broken = []
		for _p, doc in definitions(parents_only=False):
			names = {f["fieldname"] for f in doc["fields"]}
			for f in doc["fields"]:
				kind, target = f["fieldtype"], f.get("options")
				if kind == "Link" and (not target or not frappe.db.exists("DocType", target)):
					broken.append((doc["name"], f["fieldname"], "link", target))
				elif kind in ("Table", "Table MultiSelect"):
					if not target or not frappe.db.exists("DocType", target):
						broken.append((doc["name"], f["fieldname"], "table", target))
					elif not frappe.db.get_value("DocType", target, "istable"):
						broken.append((doc["name"], f["fieldname"], "not a child table", target))
				elif kind == "Dynamic Link" and target not in names:
					broken.append((doc["name"], f["fieldname"], "dynamic link", target))
		self.assertEqual(broken, [], f"schema points at nothing: {broken}")

	def test_every_fetch_from_resolves(self):
		"""A broken one fetches nothing, silently, forever."""
		broken = []
		for _p, doc in definitions(parents_only=False):
			fields = {f["fieldname"]: f for f in doc["fields"]}
			for f in doc["fields"]:
				fetch = f.get("fetch_from")
				if not fetch or "." not in fetch:
					if fetch:
						broken.append((doc["name"], f["fieldname"], fetch, "malformed"))
					continue
				source_name, target_field = fetch.split(".", 1)
				source = fields.get(source_name)
				if not source or source["fieldtype"] not in ("Link", "Dynamic Link"):
					broken.append((doc["name"], f["fieldname"], fetch, "source is not a link"))
					continue
				target = source.get("options")
				if source["fieldtype"] == "Dynamic Link" or not target:
					continue
				if not frappe.db.exists("DocType", target):
					broken.append((doc["name"], f["fieldname"], fetch, "no such doctype"))
				elif not frappe.get_meta(target).has_field(target_field):
					broken.append((doc["name"], f["fieldname"], fetch, f"{target} has no {target_field}"))
		self.assertEqual(broken, [], f"fetch_from that never fetches: {broken}")

	def test_every_read_only_field_is_populated_by_something(self):
		"""A read-only field promises a computed value. A permanently blank one
		reads as 'nothing happened', not 'not implemented'."""
		everywhere = "\n".join(
			open(p).read()
			for pattern in ("*.py", "*.js")
			for p in glob.glob(os.path.join(app_path(), "**", pattern), recursive=True)
			if "/tests/" not in p
		)
		dead = []
		for _p, doc in definitions(parents_only=False):
			if _inherits_a_foreign_controller(_p) or _parent_inherits(doc["name"]):
				continue
			for f in doc["fields"]:
				if not f.get("read_only") or f["fieldtype"] in (
					"Section Break", "Column Break", "Tab Break", "HTML"
				):
					continue
				name = f["fieldname"]
				if name in ("amended_from", "naming_series"):
					continue
				# fetch_from populates a field without any Python touching it,
				# and test_fetch_from_points_at_something_real already proves
				# the source exists. Flagging these made the check cry wolf.
				if f.get("fetch_from"):
					continue
				# A read-only field with a default is populated the moment the
				# document is created. The four inline notes on Construction
				# Settings are exactly this, and reporting them as dead was
				# wrong -- though it did find the one that had no default.
				if f.get("default") not in (None, ""):
					continue
				# `{name}: value` in a JS object literal is how a child row is
				# built before append -- a real writer that the quoted-string
				# and `.name =` patterns both walk straight past.
				if re.search(rf"\b{re.escape(name)}\s*:", everywhere):
					continue
				# The ways a field legitimately gets its value: a string key, an
				# attribute set on self or on a child row, or a SQL column
				# aliased to the fieldname and fed straight into append().
				# Each of the last two was a false positive before it was added,
				# and a check that cries wolf gets switched off.
				# `.{name} =` with a literal single space missed every
				# column-aligned assignment — `self.ze_total_co2_mt   = 0.0` —
				# and reported a dozen fields that are computed on every save as
				# never written. Match any run of whitespace instead.
				if (
					f'"{name}"' in everywhere
					or f"'{name}'" in everywhere
					or re.search(rf"\.{re.escape(name)}\s*=", everywhere)
					or f"as {name}" in everywhere
				):
					continue
				# Fields set through a computed attribute name, e.g.
				# `setattr(self, f"ze_s3_cat{n}", ...)`, which reports all
				# fifteen Scope 3 subtotals as dead while they are written on
				# every save.
				if _set_dynamically(name, everywhere):
					continue
				if (doc["name"], name) in _WRITTEN_ELSEWHERE:
					continue
				dead.append((doc["name"], name))
		self.assertEqual(dead, [], f"read-only fields nothing ever sets: {dead}")

	def test_controller_class_names_match_their_doctype(self):
		"""A mismatch cannot be imported, and migrate then DELETES the doctype
		as orphaned, printing one line while it does so."""
		wrong = []
		for path, doc in definitions():
			source = source_of(path)
			if not source:
				continue
			# frappe/model/base_document.py:113 strips BOTH spaces and hyphens.
			# Dropping the hyphen here reported "Near-Miss Report" and
			# "Pre-Startup Safety Review" as broken when both are correct.
			expected = doc["name"].replace(" ", "").replace("-", "")
			if f"class {expected}(" not in source:
				wrong.append(doc["name"])
		self.assertEqual(wrong, [], f"controller names that will be deleted on migrate: {wrong}")


class TestMoney(FrappeTestCase):
	def test_currency_is_shown_to_two_decimals(self):
		"""Unset, Frappe falls back to float precision and shows three — a
		figure that cannot exist."""
		# A client app does not change a customer's site-wide settings, so each of this app's own
		# Currency fields states its precision instead (decision 2026-11-07).
		unset = []
		for path in doctype_files():
			with open(path) as handle:
				doc = json.load(handle)
			for field in doc.get("fields", []):
				if field.get("fieldtype") == "Currency" and str(field.get("precision")) != "2":
					unset.append(f"{doc['name']}.{field['fieldname']}")
		self.assertEqual(unset, [])

	def test_no_currency_is_hardcoded_in_a_template_or_portal(self):
		hits = []
		for pattern in ("www/**/*.py", "www/**/*.html", "**/print_format/**/*.html"):
			for path in glob.glob(os.path.join(app_path(), pattern), recursive=True):
				text = open(path).read()
				if 'currency="GBP"' in text or "currency='GBP'" in text:
					hits.append(os.path.relpath(path, app_path()))
		self.assertEqual(hits, [], f"hardcoded currency: {hits}")


class TestReports(FrappeTestCase):
	def test_every_filter_the_code_reads_is_offered_in_the_ui(self):
		"""A filter accepted and never offered is one nobody can use."""
		missing = []
		for py in glob.glob(os.path.join(app_path(), "*", "report", "*", "*.py")):
			# A report's TESTS are not the report. Scanning them read
			# `filters.update(...)` and `filters.setdefault(...)` as two filters
			# named "update" and "setdefault", which no UI will ever offer.
			if os.path.basename(py).startswith(("__", "test_")):
				continue
			js = py[:-3] + ".js"
			source = open(py).read()
			used = set()
			for token in ("filters.", "filters.get("):
				start = 0
				while (i := source.find(token, start)) != -1:
					rest = source[i + len(token):]
					name = ""
					for ch in rest.lstrip("\"'"):
						if ch.isalnum() or ch == "_":
							name += ch
						else:
							break
					if name and name not in ("get",):
						used.add(name)
					start = i + len(token)
			if not used:
				continue

			# A filter the report ASSIGNS to itself is derived, not asked for.
			# labour_cost_allocation sets filters["from_date"] from the payroll
			# entry before reading it back; demanding a date picker for it would
			# invite the user to contradict the payroll period.
			for name in list(used):
				if re.search(rf'filters\[[\'"]{re.escape(name)}[\'"]\]\s*=', source):
					used.discard(name)
			if not used:
				continue

			# Frappe accepts a filter declared EITHER in the report's .js
			# (frappe.query_reports[...].filters) OR in the report JSON's
			# "filters" array. Reading only the .js reported all 20 of ZikTax's
			# report filters as missing when every one was declared in JSON —
			# 9 reports, all correct. A standard that fails a product for
			# choosing a supported style is measuring the style, not the
			# product. Corrected 5 Sep 2026.
			offered = open(js).read() if os.path.exists(js) else ""
			report_json = py[:-3] + ".json"
			if os.path.exists(report_json):
				import json as _json

				declared = _json.load(open(report_json)).get("filters") or []
				offered += " ".join(
					f'"{f.get("fieldname")}"' for f in declared if f.get("fieldname")
				)
			for name in sorted(used):
				if f'"{name}"' not in offered and f"'{name}'" not in offered:
					missing.append((os.path.basename(py), name))
		self.assertEqual(missing, [], f"filters read but never offered: {missing}")

	def test_sort_search_and_title_fields_still_exist(self):
		"""Rename a field and these keep pointing at the old name.

		Nothing warns. The doctype saves, the tests pass, and the **list view**
		throws "You do not have permission to access field: X" the moment
		anybody opens it - because Frappe asks for a column that is not there
		and the permission layer refuses it rather than reporting it missing.
		Two doctypes in this app shipped that way after a rename.
		"""
		broken = []
		for _path, doc in definitions(parents_only=True):
			names = {f["fieldname"] for f in doc["fields"]}
			# Frappe's own columns are always available.
			names |= {"name", "owner", "creation", "modified", "modified_by", "idx",
			          "docstatus", "status", "_assign", "_comments", "_liked_by"}
			for key in ("sort_field", "title_field"):
				value = doc.get(key)
				if value and value not in names:
					broken.append((doc["name"], key, value))
			for field in (doc.get("search_fields") or "").split(","):
				field = field.strip()
				if field and field not in names:
					broken.append((doc["name"], "search_fields", field))
		self.assertEqual(broken, [], f"sort/search/title naming fields that do not exist: {broken}")

	def test_a_workflow_can_actually_reach_its_own_states(self):
		"""A workflow state that updates a field after submission needs that
		field to be `allow_on_submit`, or Frappe refuses the transition.

		Both of this app's post-submit workflows shipped broken: a works order
		could be issued and then never started, completed or invoiced, and an
		ownership change could not be completed. They installed cleanly,
		appeared on the form, and nobody had ever pressed the button — which is
		the only way to find out.
		"""
		import glob
		import json
		import os

		app = app_path()
		broken = []
		for wf_path in glob.glob(os.path.join(app, "*", "workflow", "*", "*.json")):
			with open(wf_path) as handle:
				workflow = json.load(handle)
			doctype = workflow.get("document_type")
			if not doctype:
				continue
			slug = doctype.lower().replace(" ", "_")
			matches = glob.glob(os.path.join(app, "*", "doctype", slug, f"{slug}.json"))
			if not matches:
				continue
			with open(matches[0]) as handle:
				fields = {f["fieldname"]: f for f in json.load(handle)["fields"]}

			for state in workflow.get("states", []):
				field = state.get("update_field")
				if not field or str(state.get("doc_status")) != "1":
					continue
				meta = fields.get(field)
				if meta and not meta.get("allow_on_submit"):
					broken.append((workflow["name"], state["state"], f"{doctype}.{field}"))

		self.assertEqual(
			broken, [], f"workflow states that cannot be reached after submit: {broken}"
		)


class TestReachableButtons(FrappeTestCase):
	def test_a_button_gated_on_a_field_reacts_when_that_field_is_set(self):
		"""A button that only appears once a field is filled needs a handler.

		refresh runs on load, on save, and on reload -- NOT when somebody types
		into a field. So a button added inside refresh and guarded by
		`if (!frm.doc.project) return;` never appears on a NEW document: refresh
		ran while the field was empty, and choosing a value re-runs nothing.

		Found on Drawing Transmittal, where it was a dead end rather than an
		inconvenience: the guarded button fills `drawings`, `drawings` is
		mandatory, so the document could not be saved to force a refresh either.
		The only way to reach the button was to do by hand the work it exists to
		remove.
		"""
		guard = re.compile(r"if\s*\([^)]*!\s*frm\.doc\.(\w+)[^)]*\)\s*\{?\s*return")
		scripts = 0
		for path, defn in definitions():
			js = client_script_for(defn["name"], path)
			scripts += bool(js)
			if not js or "add_custom_button" not in js:
				continue
			if "refresh" not in js:
				continue
			for field in set(guard.findall(js)):
				if field in ("docstatus", "__islocal", "name"):
					continue        # not user-settable
				if not frappe.get_meta(defn["name"]).get_field(field):
					continue        # not a field on this doctype
				handler = re.search(rf"\b{re.escape(field)}\s*(:\s*function|\s*\(frm\))", js)
				self.assertTrue(
					handler,
					f"{defn['name']}: a button is gated on frm.doc.{field}, but there "
					f"is no {field} handler to re-run refresh when it is set. The "
					f"button will never appear on a new document.")
		self.assertGreater(scripts, 0, "no form script was read: CAD Pack has one")  # B208: a loop over nothing passes


class TestPrintFormatsSurviveBadData(FrappeTestCase):
	"""A print format must not throw because a Link points at nothing.

	Found on the client's site: a Daily Site Report still referenced a Project
	that had been deleted, and the format opened it with
	`frappe.get_cached_doc`, which raises DoesNotExistError. The whole document
	printed as "Error in print format on line 31: Project PROJ-0002 not found"
	-- no header, no letterhead, no report. A dangling link is a data problem
	worth one dash on the page; it is never worth a blank document, because the
	site engineer still has to hand that report to the client.

	`frappe.db.get_value` returns None for a missing record. The document
	loaders raise. This checks which one our formats reach for.
	"""

	THROWERS = ("frappe.get_cached_doc", "frappe.get_doc", "frappe.get_last_doc")

	def test_no_print_format_opens_a_link_with_a_loader_that_throws(self):
		import glob
		import os

		# app_path(), never a hard-coded app name. This line read
		# get_app_path("construction_management_solution") in the shared asset: on a
		# bench where that app happens to be installed the test PASSES while scanning
		# somebody else's print formats and asserting nothing about this product,
		# and on a clean CI it dies with ModuleNotFoundError. A test must go the way
		# the product goes.
		app = app_path()
		offenders = []
		for path in glob.glob(os.path.join(app, "**", "print_format", "*", "*.html"),
				      recursive=True):
			source = open(path, encoding="utf-8").read()
			for thrower in self.THROWERS:
				if thrower in source:
					offenders.append(
						f"{os.path.relpath(path, app)} uses {thrower}"
					)

		self.assertEqual(
			offenders,
			[],
			"a print format that loads a document dies on a dangling link; "
			"read the columns with frappe.db.get_value instead:\n  "
			+ "\n  ".join(offenders),
		)


class TestOurSectionsHoldOnlyOurFields(FrappeTestCase):
	"""A Section Break we add to a core doctype must not capture core fields.

	Frappe places a custom Section Break after its `insert_after` field and
	then treats every field up to the NEXT section break as belonging to it.
	Inserted mid-section, ours swallows the rest of ERPNext's section:

	  * Project -- inserted after estimated_costing, the FIRST of ten fields,
	    so Total Sales Amount, Total Billed, Cost Center and Company ended up
	    inside a collapsed section labelled "Advance Payment". A consultant
	    reported that a submitted order had not touched Project Costing. It
	    had; nobody could see it.
	  * Employee -- inserted after department, so Designation, Reports To,
	    Branch and Grade rendered under "Project Allocation".

	Anchor after the LAST field of the core section. This checks every one.
	"""

	OURS = ("custom_", "cms_")

	def test_no_section_of_ours_captures_a_core_field(self):
		offenders = []
		sections = frappe.get_all(
			"Custom Field",
			filters={"fieldtype": ["in", ["Section Break", "Tab Break"]]},
			fields=["dt", "fieldname", "label", "insert_after"],
		)
		for s in sections:
			if not s.fieldname.startswith(self.OURS):
				continue
			meta = frappe.get_meta(s.dt)
			custom = {f.fieldname for f in meta.get_custom_fields()}
			fields = meta.fields
			idx = next((i for i, f in enumerate(fields) if f.fieldname == s.fieldname), None)
			if idx is None:
				continue
			captured = []
			for f in fields[idx + 1:]:
				if f.fieldtype in ("Section Break", "Tab Break"):
					break
				if f.fieldtype == "Column Break":
					continue
				if f.fieldname not in custom and not f.fieldname.startswith(self.OURS):
					captured.append(f.fieldname)
			if captured:
				offenders.append(
					f"{s.dt}.{s.fieldname} ('{s.label}', after {s.insert_after}) "
					f"captures core fields {captured}")

		self.assertEqual(
			offenders, [],
			"a section of ours has swallowed ERPNext's own fields; anchor it after "
			"the LAST field of the core section:\n  " + "\n  ".join(offenders),
		)
