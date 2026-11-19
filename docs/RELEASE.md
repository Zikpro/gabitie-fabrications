# Go-live plan: Fabrication Works on gabitie.erpnext.com

Internal. Each line is ticked with evidence (who, when, what was seen), not asserted. Nothing on the live site is
done without Kamran's go-ahead for that step: the live site is read-only until he scopes the go-live.

## 0. Before the day

| # | Item | Evidence / owner |
|---|---|---|
| 0.1 | Gabitie has signed off UAT on the staging copy (dev-gabitie.frappe.cloud) | Kamran |
| 0.2 | The commit to deploy is the one the copy runs and walked: record it here | `git log -1` on main + copy check (Patch Log, served JS) |
| 0.3 | Full gate green on that commit (`smoke/gate.sh` prints GATE PASSED) | gate log |
| 0.4a | Gabitie Production app installed alongside on gabitie-test (bench gab.staging) and both apps tested together by Jodie | Kamran (Frappe Cloud) / Jodie |
| 0.4 | BAL-1 decided: Gabitie's "balances due - sales order" client script makes submitted orders open as unsaved, and each approved Change Order adds one. Fix or accept before go-live | Kamran |
| 0.5 | Pick a quiet time with Jodie; staff told not to edit CAD Packs during the update | Kamran / Jodie |

## 1. Backup and the way back

| # | Item | Evidence / owner |
|---|---|---|
| 1.1 | Frappe Cloud backup of gabitie.erpnext.com taken just before, with files | backup name and time |
| 1.2 | That backup is known to restore: the 6 Nov live backup restored cleanly to the copy | done 6 Nov (dev-gabitie) |
| 1.3 | **Rollback = restore the 1.1 backup.** Work done on live after the install is lost, so decide within the same day. **Never uninstall the app on live**: the app owns the CAD Pack DocType it took over, so uninstalling deletes the CAD Pack table and every CAD Pack | Kamran |

## 2. Install

| # | Item | Evidence / owner |
|---|---|---|
| 2.1 | Add `Zikpro/gabitie-fabrications` (branch main) to the live bench group `gab.erpnext` and deploy | Kamran (Frappe Cloud) |
| 2.2 | Install the app on gabitie.erpnext.com | Kamran |
| 2.3 | Check the install ran its patches (Patch Log): adopt_cad_pack, reconcile_fields_v2/v3, portal_menu_and_email_help, keep_worked_out_dispatch_date, seed_option_lists, staircase_dimensions_figures_only | Patch Log rows, read-only |

What the install changes on live (all seen on the copy first):

- Takes over the existing CAD Pack DocType with its records and WO naming; the WO counter continues from the highest number used.
- **WO counter (Jodie 14 Nov):** the first live CAD Pack must follow the last Airtable WO number. Jodie deletes the live test pack WO-80020681 first; after the install, Document Naming Settings > Update Series Counter, prefix `WO-`, current value = the last Airtable WO number (the next pack is that + 1). The install never moves the counter down, so this stands across migrates. Do not change CAD Pack's series list there (a property setter overrides the app's series).
- Adds the fields on Quotation, Sales Order, Item Category and Company; the Sales Order gets the Specification tab; the TPROD tab stays visible and only its old Finish field is hidden (Jodie 13 Nov), its data kept.
- Seeds the six lists (Stringer Type from the Quotation's Stringer Bar options, Tread Type, Stringer Design, Finish, Balustrade Type empty, Special Requirement Element) from defaults and values in use.
- Staircase dimensions: every Staircase Items value that is not a single figure is moved into that row's Things To Note (36 values in 27 rows on the 6 Nov copy; live may have more by go-live), and "900mm" style figures become "900". Submitted Quotations included: approved by Kamran 7 Nov.

## 3. Front-end set-up on live (site configuration, not code)

| # | Item | Seen on the copy | Evidence on live |
|---|---|---|---|
| 3.1 | Company Gabitie Group Ltd: default Holiday List "May2026 -April 2027" (CFG-1) | set and walked | |
| 3.2 | Company Gabitie Group Ltd: tick Issues CAD Packs (CFG-2) | set | |
| 3.3 | Roles Office, Sales, CAD with the permissions in `Gabitie/_build/walks/perms_setup.py` (CFG-3); Office to Jodie, CAD to Grant, Sales added to the "Sales" role profile | set, single-role walks 45/45 | |
| 3.4 | Drawing Confirmation Settings: checklist, wording, email, Change of Order Item "Change in Order", Show In-house Notes off | seeded, walked | |
| 3.5 | System Settings: Login with Email Link stays on (it already is on live) | | |
| 3.6 | Website Settings: logo alt text, footer (A11Y-1), if Gabitie wants | | |
| 3.7 | Default working days on each Item Category, and list entries: Gabitie's staff | | |
| 3.8 | ~~Phase 6 webhooks~~ **Not on live (Jodie 13 Nov):** the planning system is now the Frappe app gabitie_production on the same site and reads our DocTypes directly. Do not run wh_setup.py on live; the copy's 10 webhooks are switched off. Keep our field names fixed | switched off on the copy 13 Nov | |
| 3.10 | Balance Due on the server: run `Gabitie/_build/walks/bal_setup.py` against live (six Server Scripts, one recalculation API, the client script guarded to drafts), then call `balance_due_recalculate_all` once and check no submitted order is stale | done on the copy, bal_test.py 13/13 | |
| 3.14 | Customer sign-in (Jodie 14 Nov, JV-5): Portal Settings > Default Portal Home `/drawing-confirmations`; Website Settings > Disable Signup ticked (`_build/walks/site_portal_settings.py`). The logo loads on live already (checked 14 Nov) | done on the copy and gabitie-test 14 Nov | |
| 3.13 | Quotation > Staircase tab in two columns (Kamran 14 Nov): run `Gabitie/_build/walks/quotation_layout.py` (two layout fields, three insert-after changes, the saved field order kept in step; safe to run twice). Each Custom Field save on Quotation is slow: run it outside office hours | done and screenshotted on the copy 14 Nov | |
| 3.9 | ~~Read-only API user~~ **Not needed (Jodie 13 Nov)** | disabled on the copy | |
| 3.11 | Item Category defaults: Staircases 25+5, Buildings 30+0, Garden Office 35+0, Gabitie Fabrications 10+5, others blank; Default Drawing Requirement (Jodie 14 Nov): Staircases = Customer drawings + sign-off, Buildings and Gabitie Fabrications = Production drawings only; Balustrade Type list: Commercial, Spindle, Glass, None, Custom | set on the copy 13 Nov (`_build/walks/jodie13_setup.py`) | |
| 3.12 | Site scripts (agreed 13 Nov): run in order `scripts_fix.py`, `report_finish.py`, `balance_template.py`, `remove_off_scripts.py` (saves copies first), `google_key_move.py` then `google_key_password.py` with `NEW_GOOGLE_KEY` = Jodie's new restricted key (v15's Google Settings API Key is plain text; the second puts the key in the Password field Distance Matrix API Key and empties the plain one), `sms_token.py` (new token; give it to Jodie privately and change the three Twilio webhook URLs to end with `?token=<token>` in the same minute), `twilio_reply_fix.py`. Back up all scripts first as on the copy | all done and checked on the copy 13 Nov | |
| 3.15 | Daily alerts at 9:15 (Jodie 18 Nov): **set by the app on every migrate/install** (`site_setup.apply`, after Frappe resets job times): Scheduled Job Type `frappe.email.doctype.notification.notification.trigger_daily_alerts` = Cron `15 9 * * *` (site time). Check it in the Desk after the install, and Scheduled Job Log the next morning | test_site_setup.py; check on copy + test after deploy | |
| 3.16 | WhatsApp webhooks (Jodie 18 Nov): **leave both exactly as they are on live; change nothing at go-live** | — | |
| 3.17 | Tape Measure Equipment Issue (Jodie 18 Nov, EN 1090 log): DocType, its 1, 2, 3 numbering and every record untouched; **the app adds** a read-only Issue No. (`issue_no`, unique, not copied) given from series TAPE-.#### on each new issue (TAPE-0001 first); existing issues have none. Check after the install: field shown, a new issue numbered, old issues unchanged | test_site_setup.py; check on copy + test after deploy | |
| 3.18 | SMS token switch (3.12 `sms_token.py`): agree the minute with Jodie; she changes the three Twilio addresses at the same moment | — | |

## 4. Smoke on live (with Jodie, as Office)

| # | Check | Expected |
|---|---|---|
| 4.1 | Open a recent submitted staircase Sales Order | Specification tab; Create menu offers CAD Pack, Change Order, Drawing Confirmation |
| 4.2 | Create → CAD Pack on a real order Jodie chooses, save | Next WO number; filled from the Quotation; dates worked out |
| 4.3 | Print CAD Pack Staircase | Letter head and pictures show (PRINT-3); chart on one page |
| 4.4 | The first real Drawing Confirmation, sent by Jodie to the real customer | Email arrives; the customer can sign in and answer |

## 5. After

| # | Item |
|---|---|
| 5.1 | Error Log and Scheduled Job Log read the next morning (and the pre-existing errors in ERR-1 reviewed) |
| 5.2 | Record the commit live runs, the time, the backup name and the smoke results here |
| 5.3 | Ledger rows CFG-1/2/3, PRINT-3, DEPLOY rows updated |
