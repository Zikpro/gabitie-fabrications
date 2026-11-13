# CTO review: Fabrication Works for Gabitie (14 Nov 2026)

Internal. Covers the plan (Requirements v1.3, Plan v1.3), the app at `9d14be2`+ (main), the staging copy dev-gabitie
(runs the latest commit, patches verified 13 Nov 19:41), the site-script work and the documents in `D:\Clients\Gabitie\final`.
Live gabitie.erpnext.com is untouched and read-only.

## 1. Where it stands

| Area | State | Evidence |
|---|---|---|
| Scope of the plan (68 points) | 55 done on staging, 3 partly, 3 waiting, 3 not started, 4 no longer needed | Final Progress Report v2.2, A4 |
| Code | 17 DocTypes, 34 fields on existing forms, 7 server-logic areas, 3 customer pages, 5 prints, 9 install/update patches | `final_report_meta.json` (extracted from app JSON + copy, 14 Nov) |
| Tests | gate green, 249 tests, each fix mutation-checked; new field-contract test freezes the 175 fields the production app reads | `smoke/gate.sh`, `tests/test_field_contract.py` |
| Walks on the copy | single-role Office/Sales/CAD 45/45; lifecycle stages 1-7; real staircase order 13/13; EN 1090 route 23/23 (14 Nov); race (one approval wins) | ledger WALK-1b..5, LIFE-*, RACE-1 |
| Site scripts | agreed fixes done on the copy and re-checked after the 14 Nov deploy | Site Scripts Review v1.1, ledger JODIE-13 |
| Planning integration | changed 13 Nov: Jodie's own app gabitie_production reads our DocTypes on the same site; webhooks + API user dropped | ledger JP-1, JODIE-13 |

The core build is complete and has been exercised as real users on real-shaped data. What is missing is
not features: it is proof in the two places that matter next, **with Jodie's app installed alongside** and
**on live**.

## 2. Gaps, highest risk first

| # | Gap | Why it matters | Action | Owner |
|---|---|---|---|---|
| G1 | Never run together with gabitie_production | Her app is the planning system now. Her site still has the old 9-field CAD Pack (custom DocType) that our install adopts; her Production Job is *named* by WO number and must match on `works_order_no` (revisions are WO-…-1); her roles (Production Manager/Office) need read access to our DocTypes if her app reads with user permissions; both apps hook Sales Order. None of this is tested | Install our app on gabitie-test (bench gab.staging), run the adoption, then a joint walk: CAD Pack → DC → CCO → her job updates | Kamran (Frappe Cloud install), then us + Jodie |
| G2 | Outgoing email on live unproven | Every DC, CCO and customer sign-in depends on it. The staging copy has no outgoing account; live logged 194 "Connection refused" SMTP errors since Aug. Go-live smoke 4.4 would be the first real send | Before go-live: Jodie fixes the sending account; with Kamran's go-ahead, send one DC to an internal address on live | Jodie, then Kamran |
| G3 | Holiday List ends 30 Apr 2027 | No 2027-28 list. From about mid-March 2027 a 35-day job cannot get its dates (clear refusal, but it blocks the CAD Pack). Jodie's app also reads a holiday list | Jodie creates May 2027–Apr 2028 before Feb 2027; set as company default at the April changeover | Jodie |
| G4 | Go-live is a long manual sequence never rehearsed end to end | RELEASE.md now has the install plus 3.1–3.12: roles, settings, category values, 7 site-script steps, a new Google key, a new SMS token with the Twilio URL change in the same minute. The copy is a 6 Nov backup; live has moved on (more quotations, possibly more non-figure dimensions) | Restore a fresh live backup to a copy, run RELEASE top to bottom with the scripts, time it, fix what breaks; then go-live on the same script | Kamran (backup/restore) + us |
| G5 | EN 1090 traceability of Revise | A specification change is now a signed Change Order. A drawing correction through Revise records no reason or who decided it. A factory production control audit usually asks why each drawing revision exists | Propose: Revise asks for a "Revision reason" and keeps it, with the user, on the new versions. Small, needs Jodie's yes | Jodie to decide; us to build |
| G6 | Security residuals | The old Google key stays valid (and in every backup) until replaced. The SMS token is a URL secret, weaker than Twilio's signature (no HMAC in server scripts); it sits in the Twilio console and request logs | Jodie sends the new restricted key (we set it, she deletes the old). If stronger is wanted, the signature check belongs in app code (her app could host it) | Jodie |
| G7 | No CI | The gate runs only on our local bench; nothing re-checks a push. One test (client-name scan) only caught a slip because the full gate was run | Acceptable for a single-client app if the rule "full gate before push" holds; a GitHub Actions job is the fix if more people commit | Kamran to decide |
| G8 | UAT not started | No client sign-off yet | Send Jodie the staging login and Acceptance Testing v1.1 | Kamran |
| G9 | Defaults not entered | Default Drawing Requirement is blank on every category, so the new behaviour does nothing until Jodie fills it | Jodie enters them (or says leave blank) | Jodie |
| G10 | Old quotations without a public key | 1,628 of 1,933 have no key; the form script used to create one on opening. With it switched off, an old quotation gets a key only if re-saved | Decide: one-off backfill on staging then live, or leave | Kamran |
| G11 | Performance not measured | Quotation loads 16 client scripts (344 KB, 4–7 s to settle). Volumes are small (thousands of records), so no index risk, but no timing evidence exists (caps dimensions 6/7 at 3) | Time list views and the Quotation open on live-sized data during G4; merges (deferred by Jodie) are the real fix | us |
| G12 | Copy and live health | `1040 Too many connections` three times on the copy (CONN-1); one early-expired sign-in link (LINK-1) | Watch during UAT; check live's plan has headroom | us |
| G13 | Staff entry points | No workspace (NAV-1): staff reach CAD Packs, confirmations and Change Orders through Create buttons and search. Jodie's app has a Production workspace | Add our three lists to a workspace (front-end, no code), or to hers | Jodie / Kamran |
| G15 | No user guide or training yet | Plan phase 8 promises a short user guide and training at go-live; none exists. The flow diagram and the acceptance-testing script are not a guide | A short guide per role (Office, Sales, CAD) and a customer one-pager for the sign-in and sign-off pages; a training session with Jodie before go-live | us, Kamran to schedule training |
| G14 | Site shell accessibility | Portal pages fail axe on the site's navbar logo alt text and footer contrast (A11Y-1), not our pages | Website Settings, front end | Jodie |

## 3. Documents

| Document | Action this review |
|---|---|
| Final Progress Report | **v2.2**: Jodie's 13–14 Nov decisions, "no longer needed" status for the webhooks and API user, EN 1090 route, inputs awaited (incl. G3), go-live list (incl. G2), new A8 decision history |
| Field List | **v1.2**: section 7 rewritten for direct reads (match on works_order_no, version rules, dates, statuses, Change Order outputs); new fields; section 9 decision history |
| Acceptance Testing | **v1.1**: category days, drawing requirement, EN 1090 route, TPROD and report, script checks |
| Site Scripts Review | **v1.1**: decisions and status table on top; TAPE corrected (autoincrement form, nothing broken) |
| Project Notes | **v1.1**: only open questions, renumbered; new inputs (drawing requirements, Holiday List 2027-28, Google key, TAPE) |
| Flow Diagram | v1.1 (14 Nov), current |
| Plan, Requirements | **v1.4** each (14 Nov, after Kamran asked that every file be current): superseded points reworded to the decisions in force, with a dated changes table (Plan section 7, Requirements section 9). v1.3 recycled |

## 4. Remaining tasks

**Kamran**
1. Install Fabrication Works on gabitie-test (gab.staging) for the joint test (G1).
2. Send Jodie the staging login and the updated documents; UAT (G8).
3. Decide: public quote key backfill (G10), CI (G7).
4. Go-live rehearsal on a fresh backup, then the go-live date (G4); live email test with go-ahead (G2).
5. Close the ledger rows claimed done (STATUS-14NOV row).

**Jodie**
1. Pabbly address + missing QF orders (QF repair).
2. Default Drawing Requirement per category (G9); Holiday List 2027-28 (G3); new Google key (G6).
3. Sending email account, WhatsApp webhooks, Raven, Facebook settings; TAPE numbering wish.
4. Revision reason for Revise: yes/no (G5).
5. UAT and sign-off; joint test with her app.

**Us**
1. Joint test once installed (G1); build G5 if agreed; QF repair when the address comes.
2. Go-live rehearsal and go-live by RELEASE.md, with timings (G4, G11).
3. Post-go-live: Error Log and Scheduled Job Log next morning; first real DC with Jodie.
