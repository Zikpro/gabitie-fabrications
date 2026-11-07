# Decisions

- 2026-11-05 Build on ERPNext v15 only; v16 is a separate project (Kamran).
- 2026-11-05 All role permissions and access rights from the front end, none in the app (Kamran).
- 2026-11-05 A CCO-revised CAD Pack gets a new Drawing Confirmation; production is held until signed (Kamran).
- 2026-11-07 Tests and pre-existing errors: pre-existing live errors are reviewed later, not in this build (Kamran).
- 2026-11-07 App `fabrication_works`, repo Zikpro/gabitie-fabrications (Kamran created the repo).
- 2026-11-07 Dates recalculate only when order date, working days or company change, so a revision of an old job is not blocked by a later Holiday List.
- 2026-11-07 A dispatch date past the Holiday List, or an order before it, is refused with what to do rather than guessed.
- 2026-11-07 Currency precision: the shared standard wants a site-wide setting; a client app must not change that on a customer's site, so each Currency field in this app sets precision 2 and the test checks that.
- 2026-11-07 Which companies issue CAD Packs is a tick box on Company (Issues CAD Packs), set from the front end, so no company name is in the code. Req U7: on this client, Gabitie Group Ltd only.
- 2026-11-07 Create fills a new unsaved CAD Pack. Handrails: Quantity 2 fills Both, otherwise blank. Unclear figures stay blank with their wording in Extra Information. These follow the suggestions in Field List section 7, pending Jodie.
- 2026-11-07 Portal customers are website users with NO roles. ERPNext's Customer role was rejected because the standard API checks it, not the customer. ERPNext also gives that role to everyone in a Customer's portal users table, so the app does not use the table. A person sees a confirmation only if they signed in with the address it was sent to (fabrication_works.portal).
- 2026-11-07 A Drawing Confirmation is submitted when it is sent; customer responses are allowed on the submitted document. The CAD Pack must be submitted first.
- 2026-11-07 Checklist wording is the job form's, held on Drawing Confirmation Settings. The form's opening line named the company, so it uses {company}.
- 2026-11-07 A Change Order is submitted when sent; approval adds the Sales Order line and revises the CAD Pack. If a follow-up step fails, the customer's approval stands, the reason shows in Approval Problem and staff can Retry. An approved Change Order cannot be cancelled; a reversal is another Change Order.
- 2026-11-07 Approval leaves the new CAD Pack version as a draft for staff to enter the changed specification, then submit. The new Drawing Confirmation is also a draft, for the revised drawings (R11).
- 2026-11-07 Which item is the Change of Order line is a setting on Drawing Confirmation Settings, so the item is site data, not code.
- 2026-11-07 Uploaded files are not copied to staging: not relevant to development (Kamran). Letter head image and pictures are checked on the production site at go-live, if needed.
