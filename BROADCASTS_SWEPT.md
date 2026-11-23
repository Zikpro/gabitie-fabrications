# Broadcasts swept

New repo, 2026-11-07. To sweep from reference_broadcast_index.md before the first push beyond the skeleton.

broadcast_a_role_named_but_never_granted — clean (Office/Sales/CAD each hold rights on their DocTypes; single-role walks w14 45/45 and life1-life5 on the copy; no SPA) — 2026-11-07
broadcast_a_field_attribute_removed_from_a_declaration_never_leaves_the_site — clean on the copy (17 fixture fields match; 16 code-created carry no fetch/depends); test added bb4ad2f — 2026-11-07
broadcast_spa_form_inputs_have_no_accessible_name — fixed 44b2f37 (no SPA; axe on the portal pages at 390/1366: our link-in-text-block fixed; navbar logo alt and footer contrast belong to the site's Website Settings / Frappe shell, ledger A11Y-1) — 2026-11-07
broadcast_check_permission_on_a_system_manager_only_doctype — clean (every check_permission/has_permission is on Sales Order or our DocTypes, which Office/Sales hold; portal paths check ownership) — 2026-11-07
broadcast_a_fixture_file_frappe_cannot_find — clean (custom_field.json, property_setter.json; fresh reinstall on gabitie-fresh.local brought every field) — 2026-11-07
broadcast_bench_execute_masks_the_real_exception — clean (no bench execute in smoke/, docs or the gate; gate reads the runner's verdict line) — 2026-11-07
broadcast_a_caught_query_on_a_missing_column — clean (no hubs/dashboards; the only excepts are PermissionError pages and logged approval steps shown as Approval Problem) — 2026-11-07
broadcast_a_hook_frappe_never_calls — clean (doc_events before_insert/validate; controller hooks validate/before_submit/on_submit/before_cancel/on_cancel only) — 2026-11-07
broadcast_the_app_in_the_bench_is_not_the_app_on_the_site — clean (each copy update verified by Patch Log, served JS and field types before walking) — 2026-11-07
broadcast_a_form_save_erases_a_password_nobody_touched — clean (no Password fields, no SPA) — 2026-11-07
broadcast_a_dropped_doctype_leaves_permission_rows_behind — clean (no DocType dropped; Custom DocPerm rows only for the roles set 7 Nov) — 2026-11-07
broadcast_frappe_deep_app_audit_gap_classes — fixed e2221b4 (gapscan Q-B05 in seed_elements withdrawn: install/migrate only, one process; money-path race proven safe on the copy, two simultaneous approvals -> one line, and the second now gets a sentence) — 2026-11-07
broadcast_a_report_switch_in_json_never_reaches_a_live_site — clean (no reports) — 2026-11-07
broadcast_a_schema_check_that_only_ever_sees_the_regulators_sample_data — clean (no regulator schema) — 2026-11-07
broadcast_a_fresh_site_gets_no_desktop_icon_on_16_51 — clean for v15 (bench is v15); the app has no Workspace, staff reach it through Create buttons and search: ledger NAV-1 — 2026-11-07
broadcast_one_money_fieldname_two_currencies_under_one_parent — clean (Change Order money fields all on its own currency; no child money fields) — 2026-11-07
broadcast_a_check_that_runs_before_the_value_it_checks_exists — clean (negative-days check reads the entered value; every status Select's Cancelled is written in before_cancel; no unused ALL_CAPS constants; no reports) — 2026-11-07
broadcast_a_total_row_that_adds_up_ratios — clean (no reports or total rows) — 2026-11-07
broadcast_a_derived_figure_the_form_fills_and_the_server_trusts — clean (dates, finish flag and Change Order figures worked out on the server; the form's live totals are display only, recalculated on save) — 2026-11-07
broadcast_encryption_key_heal_password_secret — fixed (site config): v15.124 returns None on a decrypt failure with raise_exception=False, so the SMS guards refuse cleanly; the sweep found the Google key in a plain-text Data field and moved it to a Password field on dev-gabitie and gabitie-test (walks/google_key_password.py), ledger BR-14NOV — 2026-11-14
broadcast_a_test_that_can_assert_zero_things.md — fixed (9 loops, coverage asserts) — 2026-11-23
broadcast_ubuntu_latest_has_no_wkhtmltopdf.md — fixed (runs-on ubuntu-24.04; CI red 19-23 Nov) — 2026-11-23
