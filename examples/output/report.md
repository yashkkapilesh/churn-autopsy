# Coroner's Report

_A cause-of-death certificate for every customer you lost._ Source: `plotline-churn.csv` · generated 2026-12-05 · anonymized · PII redacted

![churn autopsy](https://img.shields.io/badge/churn%20autopsy-88%25%20preventable%20MRR-b22222)

- **40 accounts lost**, $28,610/mo MRR ($343,320 ARR)
- **88%** of lost MRR was preventable or possibly preventable
- Leading cause by lost MRR: **Switched to competitor**
- Unknown cause: 1 account(s) (2%); average tenure 21.9 months
- Stated reason differed from the inferred cause for 1 account(s)

## Causes of death

| Cause | Accounts | Lost MRR | Share of MRR | Also contributing | Preventable |
|---|---:|---:|---:|---:|---|
| Switched to competitor | 6 | $6,898 | 24% | 0 | Possibly |
| Champion left / reorg | 3 | $5,549 | 19% | 0 | Possibly |
| Bugs / reliability | 3 | $3,950 | 14% | 1 | Preventable |
| Missing feature | 5 | $2,768 | 10% | 1 | Preventable |
| Project ended / seasonal | 4 | $2,389 | 8% | 0 | Not preventable |
| Support quality | 2 | $2,149 | 8% | 1 | Preventable |
| Pricing / too expensive | 2 | $2,130 | 7% | 2 | Possibly |
| Low usage / no longer needed | 4 | $1,367 | 5% | 1 | Possibly |
| Budget cuts / business closed | 4 | $807 | 3% | 2 | Not preventable |
| Poor onboarding / never activated | 6 | $424 | 1% | 0 | Preventable |
| Unknown | 1 | $179 | 1% | 0 | Unknown |

## Preventable vs. not

| Verdict | Accounts | Lost MRR | Share |
|---|---:|---:|---:|
| Preventable | 16 | $9,291 | 32% |
| Possibly preventable | 15 | $15,944 | 56% |
| Not preventable | 8 | $3,196 | 11% |
| Unknown | 1 | $179 | 1% |

## By plan

| Segment | Accounts | Lost MRR | Top cause |
|---|---:|---:|---|
| Enterprise | 7 | $15,800 | Switched to competitor |
| Business | 13 | $10,090 | Missing feature |
| Team | 12 | $2,368 | Low usage / no longer needed |
| Starter | 8 | $352 | Poor onboarding / never activated |

## By tenure

| Segment | Accounts | Lost MRR | Top cause |
|---|---:|---:|---|
| 0-3 mo | 2 | $98 | Poor onboarding / never activated |
| 3-6 mo | 3 | $127 | Poor onboarding / never activated |
| 6-12 mo | 3 | $788 | Budget cuts / business closed |
| 12-24 mo | 15 | $3,898 | Switched to competitor |
| 24+ mo | 17 | $23,699 | Missing feature |

## Competitors named

- **PlanHive**: 2 account(s), $4,200/mo
- **TaskForge**: 1 account(s), $1,600/mo
- **Gantry**: 1 account(s), $199/mo
- **Kanbanana**: 1 account(s), $199/mo

## Findings and next actions

### Switched to competitor (6 accounts, $6,898/mo, Possibly)

> “We switched to PlanHive because it includes portfolio dashboards out of the box.” — Account #A212, exit survey

> “We moved to PlanHive.” — Account #1E56, exit survey

> “We went with TaskForge since it's already included in our Microsoft-style suite licence.” — Account #19D9, exit survey

- [ ] Rank competitors by lost MRR and build a one-page battlecard for the top one.
- [ ] Ask win/loss questions in the cancel flow: what did they get there that they lacked here?
- [ ] Check whether competitor losses cluster in one plan or segment.

### Champion left / reorg (3 accounts, $5,549/mo, Possibly)

> “Our parent company was acquired and the new leadership is consolidating on the corporate tool.” — Account #CC9A, exit survey

> “After the reorg, the new VP of Operations chose a different tool her old team used.” — Account #8859, exit survey

> “Our champion [name] left the company and nobody else knew how it worked.” — Account #A239, exit survey

- [ ] Require at least two engaged contacts per account above a revenue threshold.
- [ ] Watch for admin/owner changes and trigger a re-onboarding play within a week.
- [ ] Give champions an exportable 'value report' so a successor inherits the story, not just the bill.

### Bugs / reliability (3 accounts, $3,950/mo, Preventable)

> “The renewal price increase was too much and the API rate limits kept breaking our sync.” — Account #BACE, exit survey

> “The Gantt view kept crashing on large projects and we lost data twice.” — Account #AA2B, exit survey

> “Frequent outages in August hit us during a client audit.” — Account #10E8, exit survey

- [ ] Cross-reference these accounts with incident and error logs in the 90 days before cancel.
- [ ] Make reliability a named goal with an owner; publish a status page if you do not have one.
- [ ] Proactively reach out to accounts hit by an incident, before the renewal conversation.

### Missing feature (5 accounts, $2,768/mo, Preventable)

> “No SSO.” — Account #FCC9, exit survey

> “Our new security policy requires it and it's not on the roadmap.” — Account #FCC9, exit survey

> “Wish it had better reporting too.” — Account #9330, exit survey

- [ ] Tag the exact missing capabilities from the evidence and rank them by lost MRR.
- [ ] Share the ranked list with product; feed it into the next roadmap review.
- [ ] Publish workarounds or integrations for the top gap so CSMs have something to offer.

### Project ended / seasonal (4 accounts, $2,389/mo, Not preventable)

> “The project ended.” — Account #D484, exit survey

> “Client engagement ended so we don't need it anymore.” — Account #0AD8, exit survey

> “School year is over and we only needed it for the curriculum rollout project.” — Account #EC9F, exit survey

- [ ] Offer a cheap 'archive' or pause plan so finished projects keep their data with you.
- [ ] Tag seasonal accounts and schedule a reactivation touch before their next season.
- [ ] Separate these from 'real' churn in board metrics; they are expected exits.

### Support quality (2 accounts, $2,149/mo, Preventable)

> “Support was slow to respond and our tickets stayed unresolved for weeks.” — Account #82A3, exit survey

> “Terrible support experience.” — Account #CD4D, exit survey

> “Waited 9 days for a reply about a billing error.” — Account #CD4D, exit survey

- [ ] Pull first-response and resolution times for these accounts' last tickets.
- [ ] Set an escalation rule for paying accounts with 2+ open tickets older than 3 days.
- [ ] Review the evidence quotes with the support lead; they are training material.

### Pricing / too expensive (2 accounts, $2,130/mo, Possibly)

> “Honestly the renewal price jumped 30% and we couldn't justify the cost to finance.” — Account #8C35, exit survey

> “Too expensive for what we use now.” — Account #7CBD, exit survey

> “Per seat pricing doesn't fit a team that's shrinking.” — Account #7CBD, exit survey

- [ ] Audit the plans these accounts were on: is there a cliff between tiers?
- [ ] Offer a downgrade or pause path in the cancel flow before the exit door.
- [ ] Check whether 'too expensive' co-occurs with low usage; that is usually a value gap, not a price problem.

### Low usage / no longer needed (4 accounts, $1,367/mo, Possibly)

> “We just weren't using it anymore.” — Account #B67A, exit survey

> “Not using it enough to justify it.” — Account #B3BD, exit survey

> “Priorities changed after the spring.” — Account #B67A, exit survey

- [ ] Build a usage-drop alert (for example, 50% fewer weekly actives over 4 weeks) routed to the account owner.
- [ ] Send a 'what you got this quarter' value recap before renewal.
- [ ] Interview two of these accounts: did the need disappear, or did the product stop meeting it?

### Budget cuts / business closed (4 accounts, $807/mo, Not preventable)

> “Cost-cutting across the group after a rough tourist season.” — Account #BF77, exit survey

> “Budget cuts.” — Account #527E, exit survey

> “We're closing the business at the end of the month.” — Account #C622, exit survey

- [ ] Offer a pause or a lighter plan so they can come back when budgets return.
- [ ] Flag these accounts for a win-back campaign in 6-9 months.
- [ ] Check whether budget losses concentrate in one industry or company size; adjust targeting.

### Poor onboarding / never activated (6 accounts, $424/mo, Preventable)

> “Onboarding was confusing and the team never adopted it.” — Account #997C, exit survey

> “Steep learning curve for non-technical folks.” — Account #997C, exit survey

> “Signed up and never really got started.” — Account #24FB, exit survey

- [ ] Define the activation milestone and alert a human when a new account misses it by day 14.
- [ ] Review the first-run experience with three of these accounts' admins if they will talk to you.
- [ ] Add a guided setup or template for the most common use case in this segment.

### Unknown (1 accounts, $179/mo, Unknown)

- [ ] Make the cancel-flow reason field required, with a short free-text box.
- [ ] Have a human call or email the highest-MRR unknowns within a week of cancellation.
- [ ] Optionally run --llm on unknowns for a labelled second opinion.

## Case files

| Account | Plan | MRR | Primary cause | Contributing | Confidence | Evidence |
|---|---|---:|---|---|---:|---|
| Account #CC9A | Enterprise | $3,100 | Champion left / reorg | Budget cuts / business closed | 68% | Our parent company was acquired and the new leadership is consolidating on the corporate tool. |
| Account #BACE | Enterprise | $2,750 | Bugs / reliability | Pricing / too expensive | 45% | The renewal price increase was too much and the API rate limits kept breaking our sync. |
| Account #A212 | Enterprise | $2,400 | Switched to competitor |  | 79% | We switched to PlanHive because it includes portfolio dashboards out of the box. |
| Account #8859 | Enterprise | $2,200 | Champion left / reorg |  | 84% | After the reorg, the new VP of Operations chose a different tool her old team used. |
| Account #82A3 | Enterprise | $1,950 | Support quality |  | 93% | Support was slow to respond and our tickets stayed unresolved for weeks. |
| Account #1E56 | Enterprise | $1,800 | Switched to competitor | Bugs / reliability | 60% | We moved to PlanHive. |
| Account #19D9 | Enterprise | $1,600 | Switched to competitor |  | 97% | We went with TaskForge since it's already included in our Microsoft-style suite licence. |
| Account #8C35 | Business | $1,180 | Pricing / too expensive |  | 72% | Honestly the renewal price jumped 30% and we couldn't justify the cost to finance. |
| Account #D484 | Business | $1,050 | Project ended / seasonal |  | 74% | The project ended. |
| Account #7CBD | Business | $950 | Pricing / too expensive | Budget cuts / business closed | 56% | Too expensive for what we use now. |
| Account #71F8 | Business | $890 | Missing feature |  | 78% | The missing Salesforce integration was a deal breaker for our sales ops team. |
| Account #D11E | Business | $820 | Low usage / no longer needed | Support quality | 26% | No login for 64 days before cancelling |
| Account #D543 | Business | $760 | Missing feature |  | 48% | Lacks proper audit logs and permission controls that compliance needs. |
| Account #FCC9 | Business | $720 | Missing feature |  | 86% | No SSO. |
| Account #FB1B | Business | $700 | Switched to competitor |  | 68% | The app was fine and we had no complaints about price, we just built our own internal tool. |
| Account #BF77 | Business | $680 | Budget cuts / business closed |  | 68% | Cost-cutting across the group after a rough tourist season. |
| Account #AA2B | Business | $640 | Bugs / reliability |  | 86% | The Gantt view kept crashing on large projects and we lost data twice. |
| Account #0AD8 | Business | $600 | Project ended / seasonal | Low usage / no longer needed | 56% | Client engagement ended so we don't need it anymore. |
| Account #10E8 | Business | $560 | Bugs / reliability |  | 70% | Frequent outages in August hit us during a client audit. |
| Account #EC9F | Business | $540 | Project ended / seasonal |  | 65% | School year is over and we only needed it for the curriculum rollout project. |
| Account #A239 | Team | $249 | Champion left / reorg |  | 72% | Our champion [name] left the company and nobody else knew how it worked. |
| Account #4C69 | Team | $199 | Missing feature |  | 79% | The bugs weren't the problem, the mobile app is missing offline mode and our crews are on rooftops with no signal. |
| Account #8A94 | Team | $199 | Low usage / no longer needed | Missing feature | 30% | No login for 60 days before cancelling |
| Account #8DB1 | Team | $199 | Project ended / seasonal |  | 67% | Our event season is over, we will be back next spring! |
| Account #8DBF | Team | $199 | Switched to competitor | Pricing / too expensive | 53% | Moving to Gantry, it's cheaper and our agency partners already use it. |
| Account #9330 | Team | $199 | Missing feature |  | 63% | Wish it had better reporting too. |
| Account #997C | Team | $199 | Poor onboarding / never activated |  | 93% | Onboarding was confusing and the team never adopted it. |
| Account #B67A | Team | $199 | Low usage / no longer needed |  | 85% | We just weren't using it anymore. |
| Account #CD4D | Team | $199 | Support quality |  | 81% | Terrible support experience. |
| Account #EDA0 | Team | $199 | Switched to competitor |  | 78% | Switched to Kanbanana. |
| Account #3D8B | Team | $179 | Unknown |  | 0% |  |
| Account #B3BD | Team | $149 | Low usage / no longer needed |  | 86% | Not using it enough to justify it. |
| Account #24FB | Starter | $49 | Poor onboarding / never activated |  | 88% | Signed up and never really got started. |
| Account #3D1B | Starter | $49 | Poor onboarding / never activated |  | 74% | Never got past setup. |
| Account #527E | Starter | $49 | Budget cuts / business closed |  | 46% | Budget cuts. |
| Account #7762 | Starter | $49 | Poor onboarding / never activated |  | 93% | Couldn't figure out how to set up recurring tasks. |
| Account #B3C2 | Starter | $49 | Poor onboarding / never activated |  | 74% | Signed up via trial, never booked onboarding call. |
| Account #C622 | Starter | $49 | Budget cuts / business closed |  | 74% | We're closing the business at the end of the month. |
| Account #08FF | Starter | $29 | Poor onboarding / never activated |  | 53% | Last login was 5 day(s) after signup: never activated |
| Account #79A8 | Starter | $29 | Budget cuts / business closed |  | 59% | Our funding ran out this year. |

---
Generated by churn-autopsy v0.1.0. Deterministic rules; evidence quotes are verbatim.
