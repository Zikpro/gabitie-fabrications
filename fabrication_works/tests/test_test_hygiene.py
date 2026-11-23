"""Tests leave the site as they found it. TEST-LEAK-1 (23 Nov 2026): a test called another class's setUpClass, which
commits (FrappeTestCase.setUpClass runs frappe.db.commit), so every CAD Pack made earlier in its class stayed on the
site; 80 leftovers moved the Works Order counter and failed test_adoption on the next gate."""

import ast
import glob
import os

import frappe
from frappe.tests.utils import FrappeTestCase

COMMITTING = {"setUpClass", "commit"}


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
