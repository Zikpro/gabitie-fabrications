# Task ledger: Fabrication Works

Append-only. A row stays until Kamran closes it. Statuses: OPEN · CLAIMED-DONE <evidence> <date> · CLOSED by Kamran <date> "<words>".

| ID | Raised | Task | Oracle | Status |
|---|---|---|---|---|
| P5 | 2026-11-05 | Field list agreed with Jodie; then kept stable | Requirements v1.3 | OPEN: built `Field List v1.0`, Kamran to send |
| DIM-1 | 2026-11-07 | Staircase Run dimensions to number fields, keeping non-numeric wording in Things To Note; check the 5 enabled Quotation print formats first | Req G6; Jodie's answer to Field List 7C | OPEN: waits for Jodie |
| TREAD-1 | 2026-11-07 | Tread type options and carry from Quotation | Field List 7A | OPEN: waits for Jodie |
| HR-1 | 2026-11-07 | Handrails Both/Left/Right from Quantity | Field List 7B | OPEN: waits for Jodie |
| CFG-1 | 2026-11-07 | Set May2026 -April 2027 as Gabitie Group Ltd default Holiday List on staging and at go-live (still May 2025 to April 2026) | Plan 4.1 | OPEN |
| PH2 | 2026-11-05 | Phase 2: Create button, filling, numbering; QF webhook repair | Plan 5 | OPEN |
| PH3-8 | 2026-11-05 | Phases 3 to 8: prints, Drawing Confirmation, Change Order, integration, testing, go-live | Plan 5 | OPEN |
| ERR-1 | 2026-11-07 | Pre-existing live errors to review later (WhatsApp KeyError 801, failed outgoing mail, Raven push, duplicate contacts, 9:15 follow-up script) | Kamran: "later on" | OPEN |
| PH1 | 2026-11-05 | Phase 1 foundations, apart from DIM-1 | Plan 5 | CLAIMED-DONE docs/QA_2026-11-07.md 2026-11-07 |
| FILES-1 | 2026-11-07 | Restore the copy with its public and private files, needed for pictures and prints | QA report | OPEN |
| WALK-1 | 2026-11-07 | Walk as single-role Office, Sales, CAD once front-end permissions are set | testing.md 4a | OPEN |
| CAT-1 | 2026-11-07 | Default working days per Item Category (N1 in Project Notes), then walk the pre-fill | Project Notes | OPEN |
| CONN-1 | 2026-11-07 | Find the cause of `1040 Too many connections` and brief 500s on the copy; check whether live is exposed | QA report | OPEN |
| CFG-2 | 2026-11-07 | At go-live tick Issues CAD Packs on Gabitie Group Ltd | Req U7 | OPEN |
| PH2-CREATE | 2026-11-07 | Create button and filling | Req U4 | CLAIMED-DONE walk 19/19 docs/QA_2026-11-07.md 2026-11-07 |
| PH2-QF | 2026-11-05 | Repair "Sales order to QF" webhook | Req 7.1 | OPEN: waits for Jodie's address |
| PRINT-1 | 2026-11-07 | Confirm in review: in-house notes kept off both CAD Pack prints, as the CAD Pack may go to the customer. Workshop may want them | Req section 4 | OPEN |
| PRINT-2 | 2026-11-07 | Check CAD Pack prints on the copy as PDF with letter head, and pictures once files are restored; side-by-side with the workbook | Plan phase 3 | OPEN |
| DIM-2 | 2026-11-07 | The enabled Quotation formats print dimensions with raw {{row.field}}: number fields would print 2830.0 and lose 187.50. Conversion needs those formats edited too, or dimensions stay text with numeric validation. Decide with DIM-1 | Read of format_data on the copy | OPEN |
| PRINT-3 | 2026-11-07 | At go-live, see the letter head image and pictures on the production prints. Kamran 7 Nov: files stay off staging, supersedes the restore in FILES-1 and PRINT-2 | Kamran | OPEN |
| DATE-2 | 2026-11-07 | Unticking Override Dispatch Date on a job ordered before the current default Holiday List was refused, leaving the entered date (WO-80020682-1 on the copy) | Plan 4.1; walk w8 on the copy | CLAIMED-DONE `e2f3094` test + mutation, gate 208 OK 2026-11-07; not yet on the copy |
| BAL-1 | 2026-11-07 | Gabitie's client script "balances due - sales order" sets Balance Due on every load, so a submitted order whose total or advance changed later opens as unsaved and every Create is refused until Update. 31 real orders stale on the 6 Nov restore (payments after submit); each approved Change Order adds one. Site config: Kamran to decide (move to a server-side figure, or set only on drafts) | Walk w9 on the copy; count of submitted orders | OPEN: Kamran |
| DEPLOY-2 | 2026-11-07 | The copy runs `40b4bab`, not `a8d9697`/`e2f3094`: update it, then verify portal menu entry, sign-in wording and untick on a fresh pack | Patch Log and served JS on the copy | OPEN: Kamran to update |
| LIST-1 | 2026-11-07 | Lists Gabitie keeps themselves (Kamran 7 Nov): Stringer Type, Balustrade Type, Tread Type, Stringer Design, Finish, seeded from defaults, Quotation options and values in use; replaces N3 and Field List 7A as questions | Kamran 7 Nov; Field List 7A | CLAIMED-DONE `63ece4a` gate 218 OK, 5 mutations, fresh install 2026-11-07; not yet on the copy, walk F18/F19 owed |
| PRINT-4 | 2026-11-07 | Setting "Show In-house Notes on CAD Pack Prints", off by default; turns PRINT-1 into Gabitie's own choice | PRINT-1 | CLAIMED-DONE `e6dc472` gate 218 OK 2026-11-07; walk F20 on the copy owed |
| FL-2 | 2026-11-07 | Field List v1.1: list fields shown as lists the office keeps; section 7 only the development questions (handrail rule, dimensions, dispatch examples) plus N7/N8 inputs | Kamran 7 Nov: questions about development tasks only | OPEN |
| DIM-1b | 2026-11-07 | Kamran approved 7 Nov ("from my side it is approved"): clear figure kept, rest blank, wording to Things To Note; and chose numbers-only text over number fields + editing 3 Gabitie Quotation prints (DIM-2) | Kamran 7 Nov | CLAIMED-DONE `ce19424` gate 223, 4 mutations 2026-11-07; not yet on the copy: walk owed, count moved values (36 expected) |
| PORTAL-2 | 2026-11-07 | Customer list showed two change orders on one order as identical rows | Walk w12 on the copy | CLAIMED-DONE `4ba08a8` gate 224 2026-11-07; not yet on the copy |
| WALK-2 | 2026-11-07 | Walked on the copy after Kamran's update: untick restores worked-out date (DATE-2), new Finish with colour tick offered at once, unticked not offered, colour follows the tick, in-house notes setting both ways, customer reaches the list via the menu at 390px and 1280px | w10-w12 | CLAIMED-DONE walks w10/w11/w12 2026-11-07 |
| WALK-3 | 2026-11-07 | On the copy after Kamran's update (`590eb3d`): clean-up moved 36 values in 27 Quotation rows (+1 Sales Order row), none left; help on all 12 fields; save with 175-200 refused naming row/field/value; 187.5 saves, 900mm stored 900; customer list shows CCO-00002 -40.00 and CCO-00001 125.50. Closes the walks owed on DIM-1b and PORTAL-2 | w13 | CLAIMED-DONE walk w13 8/8 2026-11-07 |
| ROLES-1 | 2026-11-07 | Roles Office, Sales, CAD created on the copy and permissions set through the Role Permissions Manager (Kamran 7 Nov: "you do it from the front end"), per Project Notes N2: Office/Sales full on CAD Pack, Drawing Confirmation, Change Order (no delete), add to the six lists; Office edits Drawing Confirmation Settings and Item Category days, Sales reads Settings; CAD reads/prints CAD Pack and Change Order, reads/writes/prints Drawing Confirmation (attach drawings), reads lists. Office -> Jodie, CAD -> Grant, Sales -> Role Profile "Sales" (Owen). Record: `_build/walks/perms_setup.py` | Project Notes N2 | CLAIMED-DONE on the copy 2026-11-07; Gabitie to confirm N2; repeat on live at go-live (CFG-3) |
| WALK-1b | 2026-11-07 | Single-role walks on the copy as office-walk (Office + Sales User), sales-walk (Sales + Sales User), cad-walk (CAD only): lists open, rights on the CAD Pack form, Create CAD Pack / Change Order allowed or refused, add a Finish, Settings editable/read-only/refused, CAD attaches drawings but cannot send. 45 of 45 after replacing a fake test PDF. Test users disabled | testing.md 4a; WALK-1 | CLAIMED-DONE walks w14 + follow-up 2026-11-07 |
| CFG-3 | 2026-11-07 | At go-live, create Office, Sales, CAD and their permissions on the live site the same way, and give them to Jodie, Owen (Sales profile) and Grant | ROLES-1 | OPEN |
| CONN-1b | 2026-11-07 | `1040 Too many connections` recurred on the copy during the permissions set-up (one call of ~250), after the plan upgrade | CONN-1 | OPEN: evidence for CONN-1 |
