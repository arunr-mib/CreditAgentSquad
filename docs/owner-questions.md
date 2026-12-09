# Questions for the owner (collected while you were away)

Each has the decision taken in the meantime; overrule any and I'll rework.

1. **MMAS reference for spreading templates.** I mapped every line of both templates to the conventional sections of a standard bank spread (the structure tools like Moody's MMAS use), using only public section names. If you have licensed MMAS line codes you want matched exactly, share the list and I'll add a code-level mapping. *Taken: generic section mapping.* **Owner (20 Nov): no licensed MMAS version; keep the generic mapping.**
2. **DSCR for startups.** Added for venture borrowers with the same formula as today. A startup with negative EBITDA shows a negative DSCR (a breach); one with no debt service can't be tested. *Taken: as described.* **Owner: yes.**

## Answered

- Squad experience spec, open questions: product name "Credit Squad" on screen (for now); client file redesigned; Night for analysts, Warm paper for officers. Recorded in the spec, section 15. **Owner: yes.**

## Added while you were away (Phase 1 build)

3. **Slipped funding round: what can the officer decide?** A round that passes its expected close raises a high-priority item offering "reviewed" or "escalate to committee", outside the monthly cycle. *Taken: those two options.* **Owner: question unclear.** Reworded: when a startup's expected funding round passes its date without closing, which responses should the alert offer? Proposed (industry practice), unless the owner says otherwise: (1) ask the client for a new timeline (Squad drafts the email; default), (2) note and keep watching, (3) reserve rights, (4) escalate to the credit officer or committee. **Owner (20 Nov): agreed, these four.**
4. **"Runway falling three months running".** Implemented as three successive monthly declines (four monthly figures). *Taken: as described.* **Owner: yes.**
5. **Monthly vs quarterly packs.** A pack whose heading says one/two/four/five/seven/eight/ten/eleven months, or "month ended", is filed as monthly financials; three/six/nine months stay quarterly interim statements. *Taken: as described; the Intake agent can still disagree and a person resolves it.* **Owner: yes.**
6. **Startup DSCR deductions.** Startups have no tax-paid or distributions lines, so a DSCR covenant that names those deductions on a startup can't be tested (shown as missing data). *Taken: as described.* **Owner: yes.**
7. **A cash-flow-positive startup whose certificate says it's not in compliance.** Runway is "not meaningful", so the bank's result is compliant; the certificate's own runway figure is ignored, but its "not in compliance" flag is still reported as a disagreement. *Taken: as described.* **Owner: agreed.**

## Standing approvals (owner, 20 Nov)

1. Phase plans are pre-approved: each plan is written, the owner is told, and building starts after a 10-minute objection window.
2. Live evaluation run in Phase 3 approved up to about $15 (estimate), once the stand-in gate passes and the answer key is signed.
3. The owner will sign the new answer key; it will come as one short table.
4. Phase 4 (experience) runs in parallel with Phases 2–3 in a separate worktree.
5. The test suite may be parallelised (dev-only `pytest-xdist`).
6. Phase 5 hosting pre-approved: a new Vercel project and a new `squad2` schema in the existing Supabase project, free tiers.
7. The owner will start recruiting 4 analysts and 1 credit officer for the usability sessions.
8. Git tags: approved, then skipped by the owner (the session cannot push tags). The pre-v2 version is commit 2292b38.

## Waiting for you (end of Phase 1, 20 Nov)

1. **Start Phases 2 and 4?** Phase 1 is done and verified. I paused before the two builds to stay within "not much beyond $10 while I'm out": Phase 2 is 10 tasks and Phase 4a is 15, each built and reviewed by separate agents. Say "go" and both start (Phase 4 in its own worktree).
2. **Names to check against real companies** before anything is shown outside the team. No web search was done; the table says what to check, not what was found. Check Stripple, Tessaract, Dataflake, Veridia, Halcyon and Quillon first. *Taken: names stay as the spec lists them.* **Owner: to check.**

   | Kind | Name | Where | Check first because |
   |---|---|---|---|
   | company | Dataflake Inc | Data infrastructure | data-infrastructure names are crowded |
   | company | Lumora Health | Digital health | - |
   | company | Brightvane Energy | Climate hardware | - |
   | company | Mosswell Robotics | Robotics | - |
   | company | Halcyon Grid | Energy software | a common word used by many companies |
   | company | Quillon AI | Applied AI | close to other 'Quill' product names |
   | company | Kelvra Bio | Biotech tools | - |
   | company | Orbitline Systems | Space software | - |
   | company | Stripple Tech | Fintech infrastructure | close in sound to a well-known payments company |
   | company | Veridia Payments | Payments | close to 'Veridian', used by several companies |
   | company | Tessaract Labs | Developer tools | a spelling variant of a common word used by many products |
   | company | Pellucid Sensors | Industrial IoT | - |
   | company | Corvane Analytics | B2B SaaS | - |
   | company | Nimbusfield Security | Cybersecurity | - |
   | company | Tidewell Medical | Medical devices | - |
   | company | Ferrogate Cloud | Cloud infrastructure | - |
   | person | Imogen Farrow | chief financial officer, Dataflake Inc | - |
   | person | Tobias Wenlock | chief financial officer, Lumora Health | - |
   | person | Odalys Prentiss | chief financial officer, Brightvane Energy | - |
   | person | Reuben Castellane | chief financial officer, Mosswell Robotics | - |
   | person | Marguerite Oyelowo | chief financial officer, Halcyon Grid | - |
   | person | Sunniva Hartigan | chief financial officer, Quillon AI | - |
   | person | Lysander Boateng | chief financial officer, Kelvra Bio | - |
   | person | Evander Pruitt | chief financial officer, Orbitline Systems | - |
   | person | Cosima Aldridge | chief financial officer, Stripple Tech | - |
   | person | Anselm Okonkwo-Reyes | chief financial officer, Veridia Payments | - |
   | person | Philippa Strand | chief financial officer, Tessaract Labs | - |
   | person | Garrick Lindahl | chief financial officer, Pellucid Sensors | - |
   | person | Henrietta Voss | chief financial officer, Corvane Analytics | - |
   | person | Wilhelmina Achterberg | chief financial officer, Nimbusfield Security | - |
   | person | Barnaby Ekwueme | chief financial officer, Tidewell Medical | - |
   | person | Ignatius Valcourt | chief financial officer, Ferrogate Cloud | - |

3. **Phase 2 choices I made where the spec was silent** (plan header, rulings table; overrule any):
   - Figures for the four extra clients:
     - Corvane: $8.4M cash, $0.60M burn, RML 14.0
     - Nimbusfield: $3.3M cash, $0.40M burn, RML 8.3
     - Tidewell: $4.3M cash after the restricted account, $0.35M burn, RML 12.3
     - Ferrogate: $16.0M cash, burn −$0.25M (cash-flow positive)
   - Every client has a drawn Bank of Stoic venture term loan.
   - Ferrogate (the only client with positive EBITDA) has a DSCR covenant: DSCR of at least 1.25x on a trailing-twelve-months basis from 2026-05-31, as a second terms version, per your earlier "have DSCR as well". *Decision taken, not a question.* A trailing-twelve-months test needs twelve published months, so May 2026 is the first possible test; an earlier start would leave "cannot test" rows through the history. None of the other 15 has a DSCR covenant.
4. **SaaS figures on monthly packs:** *Built in Phase 2 Task 7.* SaaS lines (MRR, ARR, customers) come from the monthly MRR report, and a financial pack without them still spreads.

## Added in Phase 2 (21 November)

5. **MRR export for Stripple.** The file is delivered as the real `mrr_export.xlsx` and as a PDF print of the same sheet, because intake accepts PDFs only. *Taken: both exist; the print is the file that is held.* **Owner (20 Nov): accept spreadsheets.** Built (Phase 3): intake takes .xlsx and .csv as documents with cell-level citations; the Stripple export is ingested and held with one question; PDF-only agents never receive a sheet.
6. **Due days for the monthly package:** financials and certificate 30 days (spec section 3); MRR report 15; bank statements 7. The 7 and 15 are mine: "Lumora October reporting 12 days late" at an as-of of 19 November needs an item due on 7 November. *Taken: as stated.*
7. **Tidewell's cash mismatch.** The calculation records a passing variance on the ledger only, so no item is raised today. The answer key expects an exception `cash.statement_mismatch` (statements to certificate), which needs a reconciliation step built in Phase 3. *Taken: the key expects it; the live cycle now raises it (`cash.statement_mismatch`, from a reconciliation of the bank statements to the certificate, Phase 3). The calculation-only and seeding tests still pin it as outside their scope; the stand-in suite asserts the live cycle raises it.*
8. **Corvane's plan miss is a breach.** Revenue is under 80 percent of the approved plan in September and October; the certificate says so honestly, so the exception is `covenant.breach`. *Taken: as described.*
9. **Sign the new answer key.** `synthetic/books/innovation/oracle.csv` has 107 rows: 91 unsigned (63 plus 28 expected signals: covenant tests, funding events, expected exceptions and current-period signals for the 16 innovation clients) and 16 signed (the four kept borrowers' v1 rows, unchanged). It will arrive as one short table (standing approval 3).
10. **Lumora's October tests are `cannot_test`.** Lumora's October package is late (the scenario is "October reporting 12 days late"), so the October covenant tests have no figures and the key records `cannot_test`, with `intake.missing_document` exceptions for the missing bank statements and MRR report. *Taken: as stated.* Overrule if you would rather the repaired pack test cleanly.
11. **Runway falling is stricter.** Runway falling now means losing more than one month of runway per month for three months (faster than the calendar), with four meaningful runway readings; it fires for Brightvane only. Before, any three-month decline fired, which is true of almost every startup that is burning cash. *Taken by the controller; overrule if you meant any decline.* The answer key lost three unsigned rows (Dataflake, Nimbusfield, Tidewell).

## Sign the answer key (Phase 3)

The one-table sign-off (91 unsigned rows, 28 of them signals, 22 of those low severity) is in `docs/owner-signoff-2026-11-21.md`, with the rulings to know while signing. Signing is required before the live pass, and nothing live runs until you also say go on the cost estimate.


## Owner decisions, 21 November 2026 (Phase 3 gates)

- **Answer key:** "Approve all". All 91 unsigned rows of `synthetic/books/innovation/oracle.csv` signed with `evals.signoff apply` (107 of 107 now signed).
- **Live record pass:** approved on Opus 5.5 (the model the product ships with), cap **$21** (estimate mid $12.65, high $20.23; `docs/live-run-estimate-2026-11-21.md`). One client is measured first; the run stops if that projects above the cap.

## Live record pass (owner, 21 Nov: "Opus, cap $21")

- Measured spend 8.31 US dollars (from recorded token counts; the estimate was mid 12.65). Gate passed on the live record scorecards; the replay of the recordings does not pass because fact ids differ per run (a product and harness fix, not a model result). Details: `docs/HANDOFF.md`, `docs/lessons/a-recorded-model-run-cannot-replay-agents-that-cite-fact-ids.md`.
- **Re-record (21 Nov, after the Phase 3 fix waves):** approved — Covenant, Review and Early Warning agents on Opus 5.5 for both books, cap **$5** (estimate $1.50–$3.50), to start only after the full test run passes.

## Phase 4b (21 Nov) — I chose a default for each so work continues; tell me to change any

1. **Packages, review room, calendar** are not in the Squad spec. Default: Task 5 deletes them (v1 keeps them at commit 2292b38). Keep any?
2. **Agents reading figures from spreadsheets** is out of 4b. Which phase should own it? Default: after Phase 5.
3. **Kestrel Bay wrong-abstain and Pellham wording** need a small billable re-record to prove fixed. Default: none in 4b; I will bring an estimate later.
4. **"Needs you" no longer counts signals** (a signal needing a decision already raises a work item). Default: accepted.
5. **Plain-words name for bank statements:** default "Bank account statement".
6. **"Squad gathers what was asked" on a return:** default: code lists the client's documents not yet attached and a person attaches one (or drafts a request to the client); Squad attaches nothing by itself.
7. **My Portfolio order:** default: lowest runway/headroom first, then clients with no measurement (for example a late package), then cash-flow-positive clients last — a client we know least about should not sit at the bottom.
   - **Owner, 21 Nov:** keep the review room. Task 5 moves it into Squad's look instead of deleting it. Packages: keep too (owner "yes Keep packages") — Task 5 adds a Packages view in the client file and release for the portfolio manager. Calendar is deleted.

### Owner answers, 21 Nov (Phase 4b questions)
1. Keep packages and the review room; calendar deleted.
2. Agents reading figures from spreadsheets: backlog, post-MVP.
3. Kestrel Bay wrong-abstain and Pellham wording re-record: backlog.
4. "Needs you" does not count signals: agreed.
5. Bank statement label: "Bank statement" (owner, 21 Nov).
6. Asked for a fuller explanation (given in chat, 21 Nov).
7. Portfolio order agreed: lowest runway/headroom first, then not measured, then cash-flow positive last.
8. **Package release by the person who prepared it** (new, 21 Nov): today the engine refuses a release only for missing permission, draft commentary or a failed check — the same portfolio manager may prepare and release a package. The commentary inside has already been approved by a second person. Default: keep as is in 4b; say if release should need a second person.
8. Package release: no second person needed (owner, 21 Nov). The engine's current rules stand: permission, approved commentary, a passing check.
6. **Owner, 22 Nov: Squad gathers, code matches, a person confirms only when Squad is not sure.** On a return the officer states what is needed (document type and period, plus a reason). Code matches it: exactly one match is attached by Squad and said in the thread; none → Squad drafts the request to the client for the analyst to send; several or a doubtful match → Squad asks the analyst to confirm before the case goes back to the officer. No model picks evidence; the ledger records what was attached and which request it matched.
9. **Who may decide a client's case (22 Nov, final review):** default: an analyst may decide only cases of her own clients, or a case routed or assigned to her; officers, portfolio managers and credit administration are unchanged. The engine enforces this, not only the screens (before, the screens hid the button but the engine would accept another analyst's decision). Say if any analyst should decide any client. (Applied in the final fix wave, 22 Nov: a client with no analyst yet stays open to every analyst, as before; the same rule decides who may route a case or attach to it, and officers, portfolio managers and credit administration see an analyst's unassigned judgement listed as "with <analyst>", not counted as theirs.)
9. **Owner, 22 Nov:** an analyst has a fixed portfolio of clients and may decide only those clients' cases. Assignment does not widen it (a case cannot be assigned to an analyst who does not own the client), and a client with no analyst is decided by no analyst until one is named. Officers, portfolio managers and credit administration unchanged.
   - **Backlog (post-MVP):** a shared queue where any analyst can pick up any client's pending work to clear it faster (an explicit, recorded pick-up, not a silent widening of the rule).

## Phase 5 (22 Nov)
- **Hosted v2 model mode:** owner agreed — no model key on hosted v2 (agents off / recorded); live only later with owner go-ahead and an estimate.
- **squad2 reload:** yes — export the ledger, then drop and reload squad2 after the smoke test and between sessions (v1's `squad` never touched).
- **Vercel project name:** `credit-squad` (credit-squad-v2 if taken).
- **Vercel plan:** free Hobby plan for now; revisit before wider use.
- **Names check:** run a web search on the invented client and people names and show the owner a table; owner decides renames.
- **Session recording:** default notes only (not yet asked).
- **Names (owner, 22 Nov):** rename the 2 collisions, the 5 close names and Stripple Tech before outside participants see v2: Dataflake Inc, Quillon AI, Lumora Health, Halcyon Grid, Tessaract Labs, Corvane Analytics, Tidewell Medical, Stripple Tech. New names are web-checked first. Their recorded replays need a re-record later (billable, with the owner's go-ahead).

## Waiting on the owner (asked again in the morning; work continues meanwhile)
- **Standing instruction, 23 Nov:** work through the night; collect anything needing the owner here; orchestrate with Fable 5.2, sub-agents on Opus 5.5.
1. ~~Supabase session pooler host~~ — owner (23 Nov): find it yourself. No Supabase login for the CLI here and no database port from this container; two candidates (`aws-0-us-east-1.pooler.supabase.com`, `aws-1-us-east-1.pooler.supabase.com`), settled from the v2 site at deploy time (the wrong one answers "Tenant or user not found").
2. Confirm or change the 8 new client names (`docs/product/name-check-2026-11-22.md`). Default: proceed with them.
3. ~~Session recording / facilitator~~ — **owner, 23 Nov: skip formal usability sessions** (analysts may not be comfortable in an observed setting). Instead: the owner walks the hosted v2 using the kit as a checklist; analysts may be given the link to try on their own, with an optional feedback note. Phase 5 is done when the hosted v2 passes its smoke test and the owner's walk-through findings are triaged.

## Owner's walk of the hosted v2 (24 Nov)

- **Triage:** agreed order: make the explanation visible, say what really happened, plain words and hierarchy; look and feel is one pass after those. Findings and their state: `docs/product/v2-usability-findings.md`, "Owner's walk".
- **Downgrades agreed:** the Return button's look and the month picker are not blockers; the sign-in comma is not a product finding; step 15 is a walk-through fix. The Kestrel Bay "4.90x" report is withdrawn as unreproduced.
- **Word:** "chaser" is "reminder email" wherever a person reads it (the owner said this had been agreed earlier; it was not written down). The stored decision key `chaser_sent` keeps its name: it is in the ledger.
- **Document references in agent text:** a reference to a place the document has may pass the number guardrail (page ranges; a Section or Schedule after a capitalised opener).
- **Merges:** the owner approved merging the walk-through fix pull requests once CI is green (24 Nov, "go ahead and merge once ready").
- **`main`:** `slice-1/monitoring-cycle` was merged into `main` on 24 Nov with a merge commit (pull request 7), after the frozen v1 Vercel project was disconnected from GitHub on the owner's instruction.


## The clickable demo for a showing (8 Dec)

- **Freeze on `c-squad.vercel.app` lifted once (owner, 8 Dec)** for a showing to the owner's organisation the next day. Record and how to put the reference copy back: `docs/DEPLOY.md`, "Frozen: the clickable demo".
- **Asked for and deployed:** the v2 names for the three story clients; "How I got here" open on arrival; purple replaced by blue (owner gave the navy values for the light looks; for Night chose sky blue from four shown, then royal blue after seeing sky blue live). After reviewing the live site the owner asked for three more, also deployed: Night on every fresh load with three looks in the menu; the mark's centre dot teal so coral stays for risk; no UK spelling. Then a second round from a written brief, after a review of it: five named steps over the same screens; Calvere as a briefing line with the badge at 2; the contract liabilities question cut; three blues; the two fixes. From that brief the owner dropped, on advice: real vendor names and "connected" status dots for MCP (nothing is connected; plain source lines and a rail section marked as prototype instead), a fixed "all 3 figures" footer (the count stays computed), and removing the upload and the email draft.
- **Discussed and not done (owner's decision):** a four-stop guide in place of eight steps (liked, not asked for); "Open in Command Centre" opening the v1 site; moving the story to v1 borrowers (Kestrel Bay, Eastmere, Wrenfield); renaming Carly Reyes to Priya Raman.
- **Left as they are:** Quillon AI, Halcyon Grid and Tessaract Labs on the demo's My Portfolio page still carry their pre-rename names; the owner asked for three.

## Look-and-feel pass (owner, 8 Dec 2026: "go with your recommendations")

Audit: `docs/product/look-and-feel-audit-2026-12-08.md`. Three batches: foundation; the five most-seen screens; the rest.
1. **Thread order:** a pinned "Open on this client" strip at the top; history folded by month.
2. **Interactive colour:** ink buttons and links; lavender only for Squad. Cobalt is not brought back (`CLAUDE.md` updated to match the Squad spec).
3. **Looks:** Night and Warm paper ship in this pass; Cool, Lavender and Sage come back once they pass a contrast scan.
4. **Drafts:** Inter, not a serif face.
5. **Sign-in:** restyled to Squad.
6. **Presence mark:** exempt from the 240 ms animation rule (the mark only); no movement under reduced motion.

## Send first (owner, 8 Dec 2026: "No, send first")

- **Rule:** a credit officer cannot decide a case before the client's analyst has sent it to her with a view. Until then it is not in Approvals. Before this, an unsent breach was open to any officer (built that way on purpose; two tests pinned it).
- **Controller rulings, told to the owner the same day (change on the owner's word):** the rule covers every item that needs an approver's permission, not only breaches; a client with no named analyst has nobody who may send, so its cases stay open to the officer directly and the screen says so.

## Open after the look-and-feel pass (9 Dec 2026)

None blocks the work; each has a recommendation.
1. **Evidence before sending.** May a credit officer attach evidence to a case the analyst has not yet sent? Today she can. Recommendation: leave it.
2. **Breach severity.** Should a covenant breach show as critical (red) rather than high (amber)? Recommendation: red.
3. **The "Open on this client" strip.** Fixed while the thread scrolls, or scrolling with it as now? Recommendation: leave it scrolling.
4. **"Only my clients" in My Portfolio.** Ticked by default as the audit asked; a portfolio manager who also owns clients sees only their own at first. Should the default depend on role? Recommendation: unticked for portfolio managers.
5. **Evidence drawer units.** Whole dollars everywhere except the calculation table, which is in thousands. Recommendation: whole dollars in the table too.
6. **A returned case after an analyst change.** It lands with the former analyst first, then the approver may take it over. The alternative is to send it straight to the client's current analyst. Recommendation: as built.
