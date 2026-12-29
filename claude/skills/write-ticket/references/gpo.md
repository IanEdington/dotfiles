# GPO tech team conventions

## Where work lives

| Work | Home |
|---|---|
| gpo.ca WordPress theme, blocks, action forms | GitHub `gpo/gpo-ca` |
| Warehouse ETL, Qomon/CiviCRM syncs, Superset | GitHub `gpo/gpo-data` |
| Multisite platform | GitHub `gpo/canopy` |
| Page content, CRM configuration, accounts, training, communications | ClickUp |
| Qomon and Cedar rollout (change management) | ClickUp, Change Mgmt folder, Tech Implementation list (owner Nicolle Sirisko) |

Changes go to staging first; production only after review.

## Mission checks

Apply each that matches; write it as a "Done when" line.

| The ticket touches | Done-when line |
|---|---|
| Contacts, members, donors, voters (CiviCRM, Qomon, GVote, warehouse) | Personal data is not exposed in logs, screenshots, or test fixtures; real data is never copied off staging or prod |
| Fields staff edit by hand (Deceased, Do not contact, consent) | An import or sync never overwrites a staff correction; a test proves it |
| Do not contact, consent, unsubscribe | No path sends outreach to a contact who opted out |
| Donations, receipts, contribution records | Matches Elections Ontario rules for contribution limits, receipting, and records; ask who confirms compliance |
| Public pages, emails, forms | Passes WCAG AA (contrast, labels, keyboard) |
| Anonymous forms or endpoints | Bot-protected (Turnstile) before it writes to the CRM or emails organizers |
| A campaign, cutover, or training date | The date is in the ticket with what slips if it is missed |
