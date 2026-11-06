# Fabrication Works

**Purpose:** works documents for fabrication jobs on ERPNext v15: the CAD Pack that issues the Works Order Number, the specification carried Quotation to Sales Order to CAD Pack, production dates, customer Drawing Confirmation, Construction Change Order, and webhooks to the client's planning system.

Client specifics live in data, docs and this repo's name, never in identifiers. Roles and permissions are set from the front end on each site; the app grants only System Manager.

Recurring traps:
- A site's CAD Pack is adopted (custom=1 to app-owned): patch `adopt_cad_pack` removes old naming setters and backfills. Test against `tests/fixtures/site_shape.json`, exported metadata from the real site.
- Site-owned DocTypes (Staircase Run, Item Category - Enquiry) may be absent on a fresh site: fields needing them go in `setup.add_site_dependent_fields`, not fixtures.
- Live has enabled client and server scripts on Quotation and Sales Order. Walk with them on, on the cloud copy.
- 5 enabled Quotation print formats read Staircase Run dimensions: check them before those fields change type.
- Live site is strictly read-only. Test on dev-gabitie, where scheduler, webhooks and outgoing email were switched off after the restore.

<!-- zikpro:session-protocol v1 — managed block; canonical text in ~/.claude/templates/session_protocol.md, keep copies identical -->
## Session protocol — do this yourself, every session, without being asked

**Product:** Fabrication Works (client: Gabitie Fabrications) · **Tier:** GPL-3 (client app, client-neutral identifiers) · **Repo:** github.com/Zikpro/gabitie-fabrications · main · **Site:** local gabitie.local on /home/mkb_cma/harmonix-v15b; cloud dev copy dev-gabitie.frappe.cloud; live gabitie.erpnext.com READ-ONLY · **Gate:** `smoke/gate.sh`

**1. At the very start, before the user's task — run:**
`/home/mkb_cma/.claude/bin/inbox.sh /home/mkb_cma/harmonix-v15b/apps/fabrication_works`
It lists pending `ADVISORY-*.md` files, unswept broadcasts, Books Research scanner hits for
this product, and the state of `docs/TASK_LEDGER.md`. Act on all of it per
`~/.claude/CLAUDE.md` §0 (verify advisories against code; sweep broadcasts and log them in
`BROADCASTS_SWEPT.md`; judge scanner hits as hypotheses).

**2. Read `docs/TASK_LEDGER.md` in full.** It is the product's append-only task list. A task
stays until **Kamran** says close it, however old. If it says "NOT YET MIGRATED", first migrate
every open item from the source registers it lists (read them by absolute path) into the table.

**3. Your first reply states, in this order:** what this product is for (2 lines) · the
oldest 5 OPEN ledger items with ages · anything CLAIMED-DONE awaiting Kamran · pending
advisories / unswept broadcasts / scanner hits · then your plan for the user's task.

**4. While working:** follow `~/.claude/CLAUDE.md` §0 loop and the rules in `~/.claude/rules/` (testing journey in `testing.md`, controls in `engineering-controls.md`; read any that did not auto-load). Any task
raised in conversation (by Kamran, a client, a review, a scanner, a test failure you cannot fix
now) gets a ledger row the same session. Maintain `docs/FLOWS.md` (every user journey: role →
goal → steps → expected result); a flow without a walk is a gap.

**5. Before you stop:** run `python3 /home/mkb_cma/.claude/bin/portfolio_check.py <app-dir> --ratchet` (must exit 0; a rising count is a regression), then update `docs/TASK_LEDGER.md` (new rows; `CLAIMED-DONE <evidence>
<date>` where you believe something fixed — never CLOSED), `BROADCASTS_SWEPT.md`, and a
`docs/QA_<date>.md` exit report if anything was built. Commit these with the code (stage
named files). Do not push, deploy or touch a live site unless Kamran asked.
<!-- /zikpro:session-protocol -->
