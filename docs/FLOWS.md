# Flows

| ID | Role | Goal | Steps | Expected |
|---|---|---|---|---|
| F1 | Sales | Quote a staircase | New Quotation, choose Item Category, check working days, set Finish, save | Working days pre-filled from the category; editable |
| F2 | Sales/Office | Turn a quotation into an order | Submit Quotation, Create Sales Order, save | Quotation Number, notes, finish, days, specification and rows carried without retyping |
| F3 | Office | Issue a Works Order Number | New CAD Pack, save | WO-######## continuing from the last number; dates worked out |
| F4 | Office | Revise a CAD Pack | Submit, Cancel, Amend, save | WO-########-1; same Works Order No.; version 1 |
| F5 | Sales | See a refusal stated | Enter negative days, or a date past the Holiday List | Sentence naming the field or list and what to do |
| F6 | Office | Create a CAD Pack from an order | Submitted Sales Order, Create, CAD Pack, check, save | Header, specification, runs, landings, notes, days filled; unclear figures listed in Extra Information |
| F7 | Office | Try a second CAD Pack | Create again on the same order | Refused, naming the existing CAD Pack |
| F8 | CAD/Office | Print a CAD Pack | Open CAD Pack, Print | Staircases category gets Specification Chart and Layout; others get the standard print; wording not codes; in-house notes absent |
| F9 | Office | Send drawings for sign-off | Set drawing requirement, submit CAD Pack, Create Drawing Confirmation, attach PDF, Send to customer | Status Sent to customer; shown on Sales Order; customer emailed a link |
| F10 | Customer | Approve drawings | Open link, sign in, download drawings, tick every point, name, sign, Approve | Approved; date signed on the Sales Order |
| F11 | Customer | Ask for changes | Open link, add a note, Request changes | Changes requested; note kept |
| F12 | Customer | Be refused | Tick some points and Approve; or open another customer's link | A sentence saying what to do; no data shown |
| F13 | Office | Revise after changes | Revise on the confirmation, update CAD Pack, submit, attach new PDF, send | New version of both with the same Works Order No. |
| F14 | Office | Raise a change | Create Change Order from the Sales Order, describe it, enter price and days, Send | Original, earlier and total figures worked out; customer emailed |
| F15 | Customer | Approve a change | Open link, sign in, read figures, name, sign, Approve | Line on the Sales Order; new draft CAD Pack version; new draft Drawing Confirmation if there was one |
| F16 | Office | Reduce the price | Change Order with a negative price, approved | Negative line, qty 1; net total falls |
| F17 | Office | Follow-up step fails | Approval with a line refused | Approval stands; reason shown; Retry adds the line once |
| F18 | Office | Add a new option without a developer | Open Stringer Type, Balustrade Type, Tread Type, Stringer Design or Finish; New; name it (for a Finish, tick Needs Powdercoat Colour if it does); save; pick it on a CAD Pack | Offered at once on the CAD Pack (and Quotation/Sales Order for Finish); colour asked only when ticked |
| F19 | Office | Retire an option | Untick Enabled on the entry | No longer offered; documents that use it keep it |
| F20 | Office | Print In-house Notes for the workshop | Tick Show In-house Notes on CAD Pack Prints in Drawing Confirmation Settings; print a CAD Pack | In-house Notes on both prints; off again by unticking |
| F21 | Office | Record a customer's specification change from sign-off (EN 1090) | Confirmation in Changes requested, Raise Change Order, check description (customer's note), enter price and days (0 allowed), Send; customer approves | Change Order linked to the confirmation; Revise refused while it is open; on approval new CAD Pack and draft confirmation versions, same Works Order No. |
