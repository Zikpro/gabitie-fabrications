# Go-live plan: Fabrication Works on gabitie.erpnext.com

Internal. Each line is ticked with evidence (who, when, what was seen), not asserted. Nothing on the live site is
done without Kamran's go-ahead for that step: the live site is read-only until he scopes the go-live.

## 0. Before the day

| # | Item | Evidence / owner |
|---|---|---|
| 0.1 | Gabitie has signed off UAT on the staging copy (dev-gabitie.frappe.cloud) | Kamran |
| 0.2 | The commit to deploy is the one the copy runs and walked: record it here | `git log -1` on main + copy check (Patch Log, served JS) |
| 0.3 | Full gate green on that commit (`smoke/gate.sh` prints GATE PASSED) | gate log |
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
- Adds the fields on Quotation, Sales Order, Item Category and Company; the Sales Order gets the Specification tab; the TPROD tab is hidden, its data kept.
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
| 3.8 | Phase 6 notifications: run `Gabitie/_build/walks/wh_setup.py` against live with `WH_URL` = Jodie's address and a new `WH_SECRET` (give it to Jodie by a private channel, never email in clear). It makes the ten "Planning: <event>" Webhook records and the "Planning API" role and user, as on the copy | 10 webhooks + API user walked 26/26 (wh_test.py) | |
| 3.10 | Balance Due on the server: run `Gabitie/_build/walks/bal_setup.py` against live (six Server Scripts, one recalculation API, the client script guarded to drafts), then call `balance_due_recalculate_all` once and check no submitted order is stale | done on the copy, bal_test.py 13/13 | |
| 3.9 | Read-only API user: name it with Gabitie, enable it, Generate Keys on the user, and give Jodie the key and secret privately | read-only proven on the copy | |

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
