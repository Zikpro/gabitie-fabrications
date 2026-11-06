# Decisions

- 2026-11-05 Build on ERPNext v15 only; v16 is a separate project (Kamran).
- 2026-11-05 All role permissions and access rights from the front end, none in the app (Kamran).
- 2026-11-05 A CCO-revised CAD Pack gets a new Drawing Confirmation; production is held until signed (Kamran).
- 2026-11-07 Tests and pre-existing errors: pre-existing live errors are reviewed later, not in this build (Kamran).
- 2026-11-07 App `fabrication_works`, repo Zikpro/gabitie-fabrications (Kamran created the repo).
- 2026-11-07 Dates recalculate only when order date, working days or company change, so a revision of an old job is not blocked by a later Holiday List.
- 2026-11-07 A dispatch date past the Holiday List, or an order before it, is refused with what to do rather than guessed.
- 2026-11-07 Currency precision: the shared standard wants a site-wide setting; a client app must not change that on a customer's site, so each Currency field in this app sets precision 2 and the test checks that.
