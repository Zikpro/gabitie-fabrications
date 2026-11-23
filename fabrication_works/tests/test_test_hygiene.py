"""Tests leave the site as they found it. TEST-LEAK-1 (23 Nov 2026): a test called another class's setUpClass, which
commits (FrappeTestCase.setUpClass runs frappe.db.commit), so every CAD Pack made earlier in its class stayed on the
site; 80 leftovers moved the Works Order counter and failed test_adoption on the next gate. TEST-LEAK-2 (24 Nov
2026): the same, one call deeper: seed_option_lists syncs fixtures, and Frappe's fixture import commits per file."""

import ast
import glob
import os

import frappe
from frappe.tests.utils import FrappeTestCase

COMMITTING = {"setUpClass", "commit"}
# Calls in a patch's own code that commit (Frappe's fixture import commits after each file).
COMMITS_INSIDE = ("frappe.db.commit(", "sync_fixtures(", "import_doc(")


class TestTestHygiene(FrappeTestCase):
	def test_no_test_commits_or_runs_a_class_setup(self):
		files = glob.glob(os.path.join(frappe.get_app_path("fabrication_works"), "tests", "test_*.py"))
		found, tests = [], 0
		for path in files:
			with open(path) as handle:
				tree = ast.parse(handle.read())
			for node in ast.walk(tree):
				if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
					tests += 1
					for call in ast.walk(node):
						if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr in COMMITTING:
							found.append(f"{os.path.basename(path)}:{call.lineno} {node.name} calls .{call.func.attr}()")
		self.assertGreater(tests, 200, "the test methods were not found")  # B208: a loop over nothing passes
		self.assertEqual(found, [])

	def test_a_patch_that_commits_runs_under_no_commit_in_a_test(self):
		app = frappe.get_app_path("fabrication_works")
		committing = set()
		for path in glob.glob(os.path.join(app, "patches", "*.py")):
			with open(path) as handle:
				source = handle.read()
			if any(call in source for call in COMMITS_INSIDE):
				committing.add(os.path.basename(path)[:-3])
		self.assertIn("seed_option_lists", committing)  # B208: the scan recognises the patch that leaked
		found, calls = [], 0
		for path in glob.glob(os.path.join(app, "tests", "test_*.py")):
			with open(path) as handle:
				tree = ast.parse(handle.read())
			for test in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")):
				guarded = {
					id(inner)
					for block in ast.walk(test)
					if isinstance(block, ast.With) and any(getattr(item.context_expr.func, "id", "") == "no_commit" for item in block.items if isinstance(item.context_expr, ast.Call))
					for inner in ast.walk(block)
				}
				for call in ast.walk(test):
					if (
						isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == "execute"
						and isinstance(call.func.value, ast.Name) and call.func.value.id in committing
					):
						calls += 1
						if id(call) not in guarded:
							found.append(f"{os.path.basename(path)}:{call.lineno} {test.name} runs {call.func.value.id} outside no_commit()")
		self.assertGreater(calls, 0, "no test runs a committing patch: the scan looked at nothing")  # B208
		self.assertEqual(found, [])
