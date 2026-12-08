# Look and feel audit, 8 December 2026

Branch `slice-1/monitoring-cycle` at a8df89e. Audit only: no product code was changed.

How it was run:
- Everything ran locally: a scratch database seeded with the innovation book and the Squad demo, the API, and the Vite dev server. No hosted site, Vercel or Supabase was called.
- Agents were off: the API ran in live mode with no key, so no model could be called. This is also the state the owner sees on the hosted site.
- Screenshots were taken in Chromium at 1440 x 900 and 1024 x 768, at 2x scale, as Priya (analyst), Helen (credit officer) and the admin.
- Screenshots are in `docs/product/screens/audit-2026-12-08/`. File names follow `NN-screen--<look>-<width>.png`. Night is complete at both widths and Warm paper is complete at 1440. The other looks are partial (see the hand-back).
- Contrast figures are measured from screenshot pixels (WCAG ratio), or computed from the look tokens in `frontend/src/squad/looks.ts`. Each one says which.

## Verdict (why it reads as a prototype)

- Two design systems share every screen: the Squad style (15 px text, soft 9 to 14 px corners) and the old cockpit style (13 px text, sharp 2 to 6 px corners, its own buttons). The seams show on the case, the client file, the Review room and sign-in.
- Nothing is more important than anything else. Every row, card and link has the same weight. A critical breach is a 10 px dot, and on Approvals it is the same amber dot as everything else.
- Unfinished words reach the screen: "Stand-in for the item...", "No figure has been read" beside figures that are shown, "Hello, Platform.", mm/dd/yyyy, "None", raw lowercase codes such as "signed".
- Layouts break under real conditions: the evidence drawer makes the key figures overlap, the agents-off sentence squeezes the Run button and the Ask box, and the decision form is a full-width grey bar.
- Purple means two things: Squad's own work and "you can click this". With every link and primary button in lavender, Squad's colour stops meaning anything.

## Hard rules this audit holds to

- Colour carries meaning only. Provenance is a glyph. No pills on everything. At most two shadow steps. Animation 240 ms or less. Labels come from the server. Every figure keeps its source.
- Spec §13: ink primary buttons, ember only for needs-you, lavender only for Squad, text at least 3:1 in every look.
- Every proposed change below keeps to these. Where the spec and the rules disagree (motion of the presence mark), it is an owner question.

## Findings by screen

Severity: high = wrong meaning, broken layout or unreadable; medium = weakens hierarchy or trust; low = polish.

### Sign-in

- **01-signin, 01b-signin-empty-submit (night, 1440 and 1024)**
  - Wrong: it is still the v1 cockpit: a cobalt button, a different logo glyph, Warm paper colours whatever the look, and no Squad mark. It is the first screen the owner sees.
  - Breaks: spec §13 (ink primary buttons); spec §15.1 (product name and mark).
  - Severity: medium.
  - Change: rebuild `screens/SignIn.tsx` on Squad tokens: the presence mark at 48 px above "Credit Squad", an ink primary button, and the Squad input style.
- **01b**
  - Wrong: the error line appears above the button and pushes the form down by one line.
  - Breaks: taste (layout shift).
  - Severity: low.
  - Change: reserve one 20 px line under the password field for the error.
- **01**
  - Wrong: the demo-user rows look like text, not buttons.
  - Breaks: taste.
  - Severity: low.
  - Change: give each row a hover surface (`--sq-surface-2`), a pointer cursor and a "Use" affordance on the right.

### Squad home (analyst)

- **02-analyst-home, 02b-analyst-home-full (night and warm)**
  - Wrong: every item has the same weight. Severity is only a 10 px dot. The word "Critical" or "High" is screen-reader only. The ember dot marks items that need the analyst, so a critical item waiting on someone else is grey.
  - Breaks: spec §5 ("ordered by consequence" must be visible, not just sorted); CLAUDE.md "red breach or critical item".
  - Severity: high.
  - Change: in `squad/home/SquadHome.tsx`, split the list into two groups, "Needs you" and "Waiting on others". Show the severity word as a capsule only on critical and high items (the capsule is allowed for severity). Render the first critical item as a larger lead card: title at 17 px semibold, one line of why, the due date, then the action.
- **02**
  - Wrong: "waiting for you" is repeated on 7 rows.
  - Breaks: taste (noise).
  - Severity: medium.
  - Change: put it once in the group heading ("Needs you · 7"). Each row keeps only the state that differs ("reminder drafted", "with Helen").
- **02 (night and cool)**
  - Wrong: the "Squad asks" state on a row is plain bold ink, like "waiting for you", although it is Squad's question. A report that is 12 days overdue has a grey dot, the same as a routine item.
  - Breaks: spec §13 (lavender for Squad's work); CLAUDE.md (amber for needs attention).
  - Severity: medium.
  - Change: the "Squad asks" state in lavender text with the presence glyph. Overdue reporting gets the amber dot once it is past its grace period (the grace period comes from the server).
- **02**
  - Wrong: the helper line "Most serious first..." sits directly on the list with no space.
  - Breaks: taste.
  - Severity: low.
  - Change: drop it once the groups and severity words make the order visible.
- **03-analyst-home-watching, 03b-analyst-home-watching-expanded**
  - Wrong: the Watching list (21 clients) has the same weight as the needs list and wraps. Expanding a client repeats its summary text in the row below.
  - Breaks: taste (hierarchy).
  - Severity: medium.
  - Change: render Watching collapsed by default as one line per client in 13 px secondary ink, with the count in the heading. When expanded, show only what is new since the last visit.
- **02**
  - Wrong: the brand name appears three times: "Credit Squad" in the nav, "Squad" beside the mark, and "Credit Squad" in the presence line.
  - Breaks: spec §4 ("Credit Squad" above the conversation, elsewhere "Squad").
  - Severity: low.
  - Change: the nav shows only the mark and "Squad". The presence line keeps "Credit Squad".
- **04-analyst-home-ask-agents-off**
  - Wrong: the Ask box is read-only with a disabled button. In Warm the disabled Ask button measures 1.00:1 against the ground (pixel-measured), so it is invisible.
  - Breaks: spec §13 (3:1 in every look).
  - Severity: high (Warm), medium (Night).
  - Change: when agents are off, replace the composer with one full-width line in secondary ink: "Agents are off on this site, so Squad cannot answer questions here." Do not show a dead button. If a button is kept, its disabled state is a 1 px `--sq-line-strong` outline with ink-3 text (at least 3:1).
- **33-analyst-home-loading**
  - Wrong: the only loading state is one grey sentence, "Squad is reading the overnight record." There is no skeleton, and the presence mark does not show its working state.
  - Breaks: spec §4 (working state).
  - Severity: medium.
  - Change: put the presence mark in its working state and show three skeleton rows the shape of briefing items (no shimmer longer than 240 ms per step; static under reduced motion).

### Client thread

- **05-thread-cindrel-top, 09-thread-datamarrow-top, 16-thread-tavernel-not-own-client**
  - Wrong: the thread opens on the oldest document bundles. The open cases, which are the reason to be there, are below the fold. Every document title is an underlined link.
  - Breaks: spec §5 and §6 (the thread is history, but the briefing opens "at that case"); taste.
  - Severity: high.
  - Change: see owner question 1. Recommended: a pinned strip "Open on this client" at the top of `squad/thread/ClientThread.tsx` with one line per open case. History collapses into month groups ("September 2024 · 4 documents arrived"), expanded only for the current month.
- **10a-case-datamarrow-after-click-no-scroll**
  - Wrong: clicking "See the case" inside the thread left the view at the top. `ClientThread.tsx` has a scrollIntoView effect, but it did not run on this route change.
  - Breaks: spec §5 ("opens the client's thread at that case").
  - Severity: medium (needs a check: it may be timing).
  - Change: run the scroll after the case panel has rendered (on the `case` search parameter and the panel's data being ready), not only on mount.
- **14-thread-datamarrow-ask-agents-off, 12-evidence-drawer-figure (1024)**
  - Wrong: the agents-off sentence breaks the composer layout. The text box shrinks to about 220 px, the sentence sits beside it, and the Ask button drops to a second line. At 1024 the pinned composer takes about 25% of the height.
  - Breaks: W28; taste.
  - Severity: high.
  - Change: in `squad/thread/Composer.tsx`, when agents are off, render a single 40 px bar: an info glyph, then "Agents are off on this site. Squad cannot answer or run a stage here." No text box, no button. When agents are on, keep the sentence out of the composer.
- **06-thread-cindrel-squad-question**
  - Wrong: the lavender "Squad asks" card is good. The disabled Confirm button is pale: 3.10:1 in Warm (pixel-measured).
  - Breaks: borderline on spec §13 (3:1).
  - Severity: low.
  - Change: an ink primary button. Disabled state as above.
- **15-thread-calvere-draft**
  - Wrong: the draft body is set in Georgia serif (`.sq-draftbox`). The draft card is not lavender, although it says "drafted by Squad". The pinned composer covers its Send button.
  - Breaks: CLAUDE.md "one typeface (Inter)"; spec §13 (lavender for agent-written work).
  - Severity: medium.
  - Change: Inter in `.sq-draftbox`, on the paper-white evidence surface with a lavender "Drafted by Squad" label. Give the thread bottom padding equal to the composer height, so nothing sits under it.

### Case panel (in the thread)

- **07-case-cindrel-held-file, 08-case-cindrel-line-mapping**
  - Wrong: the text "Stand-in for the item the Intake/Spreading Agent raises on a live run." is shown to users.
  - Breaks: taste; trust.
  - Severity: high.
  - Change: write a real evidence note in `backend/app/seed_book.py:101` (the seed text). Example: "The file names no company; it was set aside until someone says which client it belongs to."
- **10-case-datamarrow-panel, 11-case-datamarrow-route-form-empty, 11b**
  - Wrong: the decide form and the route form are stacked, giving two competing actions. "Record decision" is a full-width grey bar with left-aligned text.
  - Breaks: taste (one primary action per view); spec §13 (ink primary buttons).
  - Severity: medium.
  - Change: in `squad/case/CasePanel.tsx`, show only the action this person can take now. The analyst sees "Send for a decision". A right-aligned ink button sized to its label, not full width.
- **07, 10**
  - Wrong: the capsules "Needs your call" and "Not yet sent to a credit officer, who decides it" wrap onto two or three lines.
  - Breaks: CLAUDE.md (capsules for severity and actionable status only; a sentence is not a status).
  - Severity: medium.
  - Change: capsule "Needs your call" only. The routing sentence becomes plain secondary text under the title.
- **10, 08b**
  - Wrong: the same figures appear in the key figures and again in Evidence. Every case says "No agent recommendation is attached..." and "Squad found 10 documents on file you can attach".
  - Breaks: taste (repetition makes nothing stand out).
  - Severity: medium.
  - Change: Evidence lists sources, not values already shown. Show "No agent recommendation" only where a recommendation was expected. Fold the documents line into the attach control.

### Evidence drawer

- **12-evidence-drawer-figure, 13-evidence-drawer-calculation (night and warm, 1440 and 1024)**
  - Wrong: when the drawer pushes the conversation aside, the key figures grid overflows. "$5,000,000", the provenance glyph and "$6,100,000" collide and run into the note text below. At 1024 the figures are clipped to their top half.
  - Breaks: "every figure keeps its source" (an overlapping figure cannot be read or traced); taste.
  - Severity: high.
  - Change: in `squad/case/KeyFigures.tsx`, replace `grid-cols-[repeat(auto-fit,minmax(124px,1fr))]` with a container query. Below 480 px of panel width, figures stack as label-left / value-right rows. Values never wrap.
- **12, 13**
  - Wrong: the drawer itself is good: clear provenance, the calculation, what is not counted. Units are mixed: "USD thousands" in the table beside "$4,600,000 US dollars" in the header.
  - Breaks: taste (one unit per view).
  - Severity: low.
  - Change: label the column "USD thousands" and show the header figure as "$4,600 thousand", or show the table in full dollars. Keep the server's unit label.

### Client file

- **20-clientfile-datamarrow-overview, 30-clientfile-cindrel-run-button-agents-off**
  - Wrong: the three-column card grid stretches cards to equal height, leaving empty cards. "No exposure figure is stored for this client." sits in a prime slot. "No figure has been read for this client yet." contradicts the spreads that are shown. The runway sparkline has no scale.
  - Breaks: taste; "bars and meters show plot positions only; every number beside them is stored" (the sparkline needs its stored figures).
  - Severity: medium.
  - Change: in `squad/clientfile/views.tsx`, use a two-column layout with `align-items: start`. Hide empty cards and list missing items in one "Not on file" line at the end. Fix the wording (see placeholders). Label the first and last sparkline points with their stored values.
- **30-clientfile-cindrel-run-button-agents-off**
  - Wrong: the Run button is a 12 px disabled lavender button. The agents-off sentence is squeezed beside it into a narrow column of six lines. Measured on Night: button text 3.72:1, sentence 8.62:1. Measured on Warm: white on lavender 2.78:1.
  - Breaks: spec §13 (3:1; ink primary buttons); W28.
  - Severity: high.
  - Change: in `squad/clientfile/RunStage.tsx`, when agents are off, hide the button and show one full-width line under the stage title: "Agents are off on this site, so stages cannot run here." When on, an ink button at 34 px.
- **21-clientfile-datamarrow-spreads, 21b**
  - Wrong: every row label is bold, so totals do not stand out. The column header "· 5 mo" wraps. The header does not stick on scroll. Provenance glyphs are good.
  - Breaks: taste (hierarchy).
  - Severity: medium.
  - Change: regular weight for line items, semibold with a top rule for totals and subtotals (from the server's row kind). Sticky header. `white-space: nowrap` on period headers.
- **22-clientfile-datamarrow-covenants, 22b**
  - Wrong: the earlier-periods table is a wall of "Compliant". "Compliant, variance" is plain text, not amber. Only the breach has a capsule.
  - Breaks: CLAUDE.md (amber for needs attention).
  - Severity: medium.
  - Change: earlier periods show only exceptions in words; "Compliant" becomes a quiet check glyph with the word for screen readers. "Compliant, variance" uses amber text.
- **23-clientfile-datamarrow-documents, 23b**
  - Wrong: no filter, no grouping, no count. Every title is a bold underlined link. "None" in the period column. The period repeats in both the title and its own column.
  - Breaks: W28; taste.
  - Severity: high (W28).
  - Change: see the W28 section.
- **24-clientfile-datamarrow-funding**
  - Wrong: the status shows as raw lowercase "signed".
  - Breaks: "labels come from the server" (the label, not the code).
  - Severity: low.
  - Change: render the server's label ("Signed"). If the server sends only the code, add the label to the API response.
- **25-clientfile-datamarrow-loans**
  - Wrong: one sparse card with the terms as a run-on sentence.
  - Breaks: taste.
  - Severity: low.
  - Change: a two-column term list (label / value, tabular numerals), each value with its source glyph.
- **26-clientfile-datamarrow-reviews**
  - Wrong: bare empty sentences.
  - Breaks: taste.
  - Severity: low.
  - Change: use `design/EmptyState.tsx` with a one-line reason and the next action ("Reviews are scheduled from the Review room").
- **27-clientfile-datamarrow-packages, 27b**
  - Wrong: the primary button is lavender.
  - Breaks: spec §13.
  - Severity: medium (part of the system fix).
  - Change: ink primary (system change below).
- **29-clientfile-datamarrow-history, 29b**
  - Wrong: a raw log. It shows the time but no date, "System" in bold on every line, and raw lowercase codes. The filter checkbox sits inside a full-width box.
  - Breaks: "labels come from the server"; taste.
  - Severity: medium.
  - Change: group by day with a date heading. Show the actor only when it changes. Show the server's event label. Make the checkbox a plain inline control above the list.

### My Portfolio

- **31-portfolio, 31b**
  - Wrong: the trend bars barely vary, and dashed bars stand in for "unmeasured". Names are bold underlined links. The Open column is mostly zeros. "Only my clients" is off by default on a page called "My Portfolio". No status or headroom column.
  - Breaks: spec §3 (by RML or headroom, with trend); "unmeasured metrics are null" (show a dash, not a bar).
  - Severity: medium.
  - Change: in `squad/portfolio/Portfolio.tsx`, sort by the most consequential status. Show headroom or RML as a stored number, with the bar only as its plot. Unmeasured is an en dash. Show the open count only when it is above zero. "Only my clients" on by default. Names in regular ink, the row as the link (hover tint).

### Review room

- **32-review-room, 32b**
  - Wrong: the header differs from every other page (a "CREDIT SQUAD" eyebrow from the old PageHeader). The native date input shows mm/dd/yyyy. The placeholder "Quarterly portfolio review" sits on a monthly book. "Textual notes from the meeting are not captured here yet." The buttons are disabled lavender.
  - Breaks: taste; spec §13.
  - Severity: medium.
  - Change: in `squad/review/ReviewRoom.tsx`, use the Squad page header. A date field that shows "8 Dec 2026". A neutral placeholder ("Portfolio review, December 2026"). Remove the notes sentence until notes exist. Ink buttons.

### Approvals (credit officer)

- **41-approvals-none-chosen (night and warm)**
  - Wrong: all five rows have the same amber dot (pixel-measured in Warm: rgb 143, 90, 0 on every row), including the critical breaches. Without `.sq-row-needs`, `.sq-sev-critical` maps to the warning colour. No severity word, no age, no analyst view.
  - Breaks: CLAUDE.md "red breach or critical item".
  - Severity: high.
  - Change: in `squad/squad.css`, make `.sq-sev-critical` red everywhere. In `squad/approvals/Approvals.tsx`, show a severity capsule for critical and high, the age ("waiting 3 days"), and the analyst's view in one line.
- **41**
  - Wrong: the right pane is empty except for one sentence until a row is chosen.
  - Breaks: taste.
  - Severity: medium.
  - Change: open the first (most serious) decision by default at 1440 and wider. At 1024, use the list full width and open the case on its own view.
- **42-approvals-case-datamarrow, 45-approvals-case-briarstone**
  - Wrong: the case pane has no header (no client, title or severity) and starts with a stray divider.
  - Breaks: taste.
  - Severity: medium.
  - Change: the header is the client name, the case title at 20 px, the severity capsule, and who sent it and when.
- **43-approvals-decide-form-disabled, 43b-approvals-decide-form-ready**
  - Wrong: a selected choice card shows only its radio dot. "Record decision" is a full-width near-white bar with left-aligned text.
  - Breaks: taste; spec §13.
  - Severity: medium.
  - Change: in `design/ChoiceCard.tsx`, the selected card gets a 2 px ink outline and the `--sq-surface-2` tint. "Record decision" becomes a right-aligned ink button.
- **42 (not a look issue, flagged)**
  - Helen sees Datamarrow as waiting for her decision, while Priya's case says "Not yet sent to a credit officer". One of the two states is wrong. This needs checking against `backend/app/squad/cases.py` (build_approvals) and the case routing state.

### Admin and Oversight

- **50-admin-home-nothing-needs-you**
  - Wrong: "Hello, Platform."
  - Breaks: taste.
  - Severity: low.
  - Change: greet with the person's display name. For a service account, use "Good morning" alone.
- **50, 51-oversight-activity**
  - Wrong: the Oversight nav item sits below the client list.
  - Breaks: spec §3 (places come before lists).
  - Severity: low.
  - Change: in `squad/shell/SquadNav.tsx`, place Oversight with My Portfolio and Review room.
- **51 to 55 (activity, ledger, governance, evaluations, clock)**
  - Wrong: empty states are bare sentences: "No agent has run in this database yet." "No evaluation has been run in this database yet."
  - Breaks: taste ("in this database" is developer language).
  - Severity: low.
  - Change: `design/EmptyState.tsx` with plain words: "No agent runs yet. Runs appear here as soon as a stage runs."

### The Warm paper look (and the other light looks)

- **02-analyst-home--warm-1440, 41--warm-1440**
  - Wrong: cards nearly vanish. Pixel-measured: card against ground 1.11:1, card border against ground 1.21:1. Links and primary buttons are purple, the same colour as Squad's work.
  - Breaks: spec §13 (lavender only for Squad); taste.
  - Severity: high (Warm is the default look for credit officers).
  - Change: in `squad/looks.ts`, raise `line` to at least 1.5:1 against the surface, and use a white card surface on the paper ground. See the system section for the interactive colour.

## Cross-cutting system issues

- **Two design systems on one screen**
  - Squad CSS uses a 15 px base and 9 to 14 px corners. The legacy Tailwind tokens use 13 px body text and 2 to 6 px corners.
  - Type sizes in use: 11, 12, 13, 14, 15, 16, 17, 20, 26 and 34 px. Corner radii in use: 2, 4, 6, 8, 9, 10, 11, 12, 14 and 999 px.
  - Fix: one type scale (12, 13, 15, 17, 20, 26) and three radii (6 for inputs and small controls, 10 for cards, 999 for capsules and avatars), defined once in `frontend/src/squad/looks.ts`. Map the legacy tokens in `frontend/src/design/tokens.css` and `frontend/src/styles.css` onto them, so the case panel, the key figures, the Run button and the Review room follow.
- **Two button systems**
  - `.sq-btn` is 34 px; `design/Button.tsx` is 32 or 28 px, and its cobalt maps to lavender.
  - Fix: one button in `design/Button.tsx` with primary (ink), secondary (outline), quiet (text) and needs-you (ember) variants, 34 px and 28 px sizes. `.sq-btn` in `squad/squad.css` uses the same tokens.
- **The interactive colour is lavender**
  - `legacyTokens()` maps `--cobalt` (interactive) to Squad lavender. Every link and primary button is lavender, so Squad's colour no longer marks Squad's work.
  - Fix: see owner question 6. Recommended: ink primary buttons and ink underlined links, with lavender only for Squad. The change is in `squad/looks.ts` (`legacyTokens()`) and `design/tokens.css`.
- **Severity is not visible**
  - Severity words are screen-reader only, and `.sq-sev-critical` falls back to amber outside "needs you" rows.
  - Fix: `squad/squad.css` (`.sq-sev-*`) and `design/Tag.tsx`: critical is red, high is amber, in every context. The severity capsule is shown for critical and high.
- **Links everywhere**
  - Document titles, client names and every "Open" are underlined links, so nothing reads as the main action.
  - Fix: rows are the link (hover tint plus a chevron). Underlines are kept for links inside running text. `design/DataTable.tsx`, `squad/thread/messages.tsx`.
- **Disabled states fail contrast**
  - Computed from the tokens: disabled primary text against its background is about 3.0:1 in the light looks and 4.1:1 in Night. Pixel-measured: Warm disabled Ask 1.00:1, Warm disabled Confirm 3.10:1, Warm Run button 2.78:1.
  - Fix: one disabled style in `squad/squad.css` and `design/Button.tsx`: outline plus ink-3 text, at least 3:1 in every look. Better still, hide actions that cannot be taken and say why once.
- **Surfaces do not separate**
  - Computed from the tokens: line against surface 1.26 to 1.35:1; surface against ground 1.09 to 1.12:1, in all five looks. All text pairs pass 4.5:1 (ink-3 on ground: Night 6.41, Warm 4.90).
  - Fix: `squad/looks.ts`: raise `line` to at least 1.5:1 against the surface, and keep one shadow step for cards (two in total, with the drawer).
- **The agents-off state is handled screen by screen**
  - Each screen bolts its own sentence onto a disabled control, which breaks layouts.
  - Fix: one shared `AgentsOff` line component (in `squad/presence/Presence.tsx` or a new `squad/shell/AgentsOff.tsx`), used by `Composer.tsx`, `RunStage.tsx` and the home Ask box. The presence line can also say "Agents off" once.
- **Empty states**
  - Bare sentences with developer words ("in this database").
  - Fix: `design/EmptyState.tsx` with a title, one line of why, and the next action. Use it in `views.tsx`, `Oversight.tsx` and `ClientThread.tsx`.
- **Wrapping capsules**
  - Fix: `design/Tag.tsx`: `white-space: nowrap`; a capsule holds one or two words. Longer state goes into plain text.
- **Draft typeface**
  - Fix: `.sq-draftbox` in `squad/squad.css` uses Inter.

## W28 items

- **Priority hierarchy on the briefing** (02, 03)
  - Today: one flat list, severity as a 10 px dot, the severity word hidden.
  - Proposed:
    - Two groups, "Needs you" and "Waiting on others". The order comes from the server; nothing is re-sorted in the browser.
    - The first critical item as a lead card.
    - Severity capsules on critical and high only.
    - Watching collapsed.
- **Priority hierarchy on Approvals** (41, 42)
  - Today: every row is the same amber dot, including critical breaches.
  - Proposed:
    - Red for critical, amber for high.
    - A severity capsule, the age and the analyst's view on each row.
    - The most serious decision open by default.
    - A header on the case pane.
- **Placeholders shown to users**
  - "Stand-in for the item the Intake/Spreading Agent raises on a live run." (two cases; `backend/app/seed_book.py:101`)
  - "No exposure figure is stored for this client." (`squad/clientfile/views.tsx:47`)
  - "No figure has been read for this client yet." beside spreads that are shown (`views.tsx:81`)
  - "Nothing has been taught for this client yet." (`views.tsx:98`)
  - "None" and "Not recorded" in the Documents table (`views.tsx:226-227`)
  - "Textual notes from the meeting are not captured here yet." and the placeholder "Quarterly portfolio review" (`squad/review/ReviewRoom.tsx:133`)
  - mm/dd/yyyy in native date inputs (Review room)
  - "No agent has run in this database yet." and "No evaluation has been run in this database yet." (`squad/oversight/Oversight.tsx:38, 176`)
  - "No agent recommendation is attached..." and "Squad found 10 documents on file you can attach" on every case (`squad/case/CasePanel.tsx`, `parts.tsx`)
  - "Hello, Platform." (admin home)
  - "Nothing here yet..." on an empty thread (`squad/thread/ClientThread.tsx:65`)
  - Raw status "signed" on Funding, raw lowercase codes on History
- **Filter on Documents** (23, 23b)
  - Proposed in `squad/clientfile/views.tsx`:
    - A count in the heading ("Documents · 10").
    - A row of filters above the table: kind (statements, certificates, agreements, other), period, and status (on file, held). Each filter shows its count, and the values come from the server's labels.
    - Group by period, newest first.
    - Titles in regular ink, without the period repeated. The row opens the document.
    - An en dash, not "None", where no period applies.
- **The agents-off sentence by Run** (30)
  - Today: a 12 px disabled lavender button, with the sentence squeezed beside it into six lines. Warm measures 2.78:1.
  - Proposed: hide the button when agents are off. Show one full-width line under the stage title, using the shared AgentsOff component. The same fix applies to the thread composer (14) and the home Ask box (04).

## The pass, in three ordered batches

### Batch 1: foundation (tokens, type, buttons)

- Changes:
  - One type scale and three radii in `squad/looks.ts`, with the legacy tokens mapped onto them in `design/tokens.css`.
  - Ink primary buttons and ink links; lavender only for Squad.
  - One button component with a disabled state that passes 3:1.
  - Severity colours fixed (critical red everywhere).
  - Stronger lines and card surfaces in the light looks.
  - Inter in drafts. Capsules that do not wrap.
- What the owner would see:
  - Purple disappears from buttons and links. Where it remains, it means Squad.
  - Critical items turn red on Approvals.
  - Cards are visible in Warm paper.
  - The case panel and the client file stop looking like a different product.
  - No layout changes yet.

### Batch 2: the five most-seen screens

- Changes:
  - Squad home: the "Needs you" and "Waiting on others" groups, the lead card, severity capsules, Watching collapsed, a loading skeleton.
  - Client thread: the pinned "Open on this client" strip, history by month, the agents-off bar instead of a broken composer, the scroll-to-case fix, the draft on paper.
  - Case panel: the key figures that survive the drawer, one primary action, no repeated figures or canned lines.
  - Approvals: the row content (severity, age, analyst view), the first decision open, the case header, the selected choice card, a right-aligned ink button.
  - Evidence drawer: one unit per view.
- What the owner would see:
  - The most serious thing on each screen is obvious at a glance.
  - Opening a client lands on what is open.
  - No overlaps with the drawer open.
  - No dead buttons when agents are off.

### Batch 3: the rest

- Changes:
  - Client file: the Documents filter and grouping, the overview layout, spreads hierarchy, covenants exceptions, the Run button, History by day, the Loans term list, server labels.
  - My Portfolio, the Review room, Oversight, sign-in.
  - Every placeholder in the W28 list rewritten or removed.
- What the owner would see:
  - Every screen in one style, sign-in included.
  - Documents can be filtered.
  - No stand-in text, developer words or raw codes anywhere.

## Owner questions

1. **Thread order.** Add a pinned "Open on this client" strip and collapse history by month, or keep the thread purely chronological?
   - Recommendation: the pinned strip with history by month. The thread stays the record, but it opens on what needs work.
2. **Presence-mark motion against the 240 ms rule.** The mark's orbit (9 s), breathing (2.4 s) and ripple (0.9 s) exceed 240 ms. Spec §4 asks for them.
   - Recommendation: a written exemption for the presence mark only, with movement off under reduced motion. Everything else stays at 240 ms or less.
3. **Five looks or two.** Each look multiplies the contrast work, and the light looks share the same weak lines.
   - Recommendation: Night and Warm paper for this pass. Restore Cool slate, Lavender mist and Sage once both pass a contrast scan.
4. **The draft typeface.** Drafts use Georgia serif, against the one-typeface rule.
   - Recommendation: Inter, on the paper-white evidence surface.
5. **Sign-in.** It is still the v1 cockpit style.
   - Recommendation: restyle it to Squad in batch 3.
6. **The interactive colour.** (a) Ink primary buttons and underlined ink links, with lavender only for Squad, or (b) bring cobalt back as the interactive colour.
   - Recommendation: (a), as spec §13 says. Note: CLAUDE.md still says "cobalt interactive", so one of the two needs updating.
