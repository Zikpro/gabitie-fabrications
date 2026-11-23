# Advisories judged 23 Nov 2026

## ADVISORY-books-research-index-2026-11-21.md
- B29 permission test as Administrator, check-that-cannot-pass, ASVS V8.2.2, V8.2.3: ✅ clean (scanner's negative result, nothing to do).
- ASVS V8 standing items (8.1.1 role x DocType x field rule set; 8.4.1 tenant-by-name): ❌ 8.4.1 withdrawn, one company and one tenant per site; 🔴 8.1.1 owed as a ledger proposal (BR-8.1.1).
- B208: see below.

## ADVISORY-silent-pass-tests-2026-11-21.md (B208, 9 candidates)
All 9 were loops that pass when their input is empty. ✅ fixed: each now asserts what it covered.
| test | fix |
|---|---|
| test_module_standard `test_no_tab_break_opens_an_empty_tab` | counts Tab Breaks checked, > 0 |
| test_module_standard `test_standard_print_formats_can_find_their_own_html` | counts the app's print formats, >= 5 |
| test_module_standard `test_a_button_gated_on_a_field_reacts_when_that_field_is_set` | counts form scripts read, > 0 |
| test_site_configuration `test_fixture_files_are_named_as_frappe_looks_for_them` | exactly 2 fixture entries |
| test_site_configuration `test_every_fixture_row_is_this_apps_module` | each fixture file has rows |
| test_site_configuration `test_doctypes_grant_only_system_manager` | >= 15 DocType files |
| test_site_configuration `test_code_never_checks_a_role_name` | > 20 Python files |
| test_site_configuration `test_no_client_name_in_identifiers` | > 50 files, and this test file among them |
| test_prints `test_no_class_clashes_with_the_sites_print_styles` | > 50 class attributes read |
Mutation-checked: doctype glob and Python glob pointed at nothing -> both tests fail (they passed before).
