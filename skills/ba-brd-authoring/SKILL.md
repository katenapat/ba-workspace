---
name: ba-brd-authoring
description: "Write, extend, gap-check or revise a BRD with the team's playbook - dated source register, every rule traced to a source, flows walked as role × status × event, BR/FR tables with ID, priority and source, open items with owners, EN/TH or Thai, then the Word file from a blank template (web system, approval workflow, system connected to another one). Use for ทำ BRD, เขียน BRD, แก้ BRD, เพิ่มหัวข้อใน BRD, gap analysis BRD กับ MOM, ตรวจ BRD ก่อนส่ง, reviewer comments on a BRD, or any requirement document built from MOMs, recordings, Figma, the real system and BA input."
---

# BRD authoring

A BRD is not "writing a document". It is assembling the picture of a system from several sources and proving that every piece says the same thing. Split the work that way:

- **Claude**: reads, summarises by topic, compares sources, finds gaps and ripple effects, keeps EN/TH wording consistent, and does the mechanical work on files.
- **BA / domain owner**: owns the rules nobody wrote down, decides which source wins in a conflict, knows what the customer will accept, and picks the final wording.

Never fill a hole with what a BRD "usually has". A rule without a source becomes `[TBC]` or an open question, and anything that belongs to someone else (legal, the HR team, the customer's IT) goes to them as an open item with an owner.

Reply to the user in Thai unless they write in English. Read `references/house-rules.md` once per session if no other BA skill has loaded it yet.

## Working loop

sources → draft → BA confirms or corrects → trace the ripple → compare with the sources

- Draft everything the sources support, then ask about the rest in one batch. Never draft a rule that isn't in the sources: four questions asked before writing a cancel feature finish it in one round, a guessed status takes four.
- When the BA describes the core of a new feature, ask about what is missing (who can do it, from which statuses, who gets notified) before writing that part.
- Respect the length asked for ("แบบคร่าวๆ", "ไม่ต้องยาวมาก"); don't pad.
- Given a Figma link or a mock-up, open it and write from the screen instead of from a verbal description. Field names and flow only: a design doesn't give rules.
- A value that isn't confirmed yet can go in, visibly marked: red text plus `[TBC]` in Word, and a row in the open items.
- When the BA says not to stop, go on to the end and list the readings you took, so they can be reversed.

## Inputs

Look first at what came with the request, then in the connected folder and the Project. None of these is a condition: a BRD starts from what there is, and what is missing becomes `[TBC]` and one round of questions.

| | What to use |
|---|---|
| The book to start from | This project's latest BRD in Word, an unfinished draft or one already sent; otherwise the team's or customer's template, or a blank one (below) |
| What was agreed | The kickoff deck for the scope and what is left out, the PMO slides, and every MOM, transcript or note on the subject with its date. Decisions are mostly in what was said, not on the slides |
| What the team settled since | The Jira tickets of this work with their comments, read only. An answer there closes a `[TBC]` for the team, not yet for the customer |
| How it should work | The requirement or user journey deck. For a form also the one the customer uses today and its field list |
| What the screens look like | A DEV or UAT link, a Figma link, or a mock-up from the dev team (pictures or a link) |
| How the product behaves | When the project builds on an existing product: its spec and KB, see "Product knowledge" in `references/house-rules.md` |

When the request is only "ทำ BRD ให้หน่อย", ask once for all of it, in words like these, and start with whatever the BA sends:

> เปิด folder ของ project นี้ให้ได้เลย (กด + > Add folder) จะหา file เอง หรือแนบเท่าที่มี: BRD ล่าสุดของ project นี้ถ้ามีแล้ว หรือ template ของ team, deck kickoff, deck requirement หรือ user journey, slide PMO กับ MOM หรือ transcript ทุกครั้ง และภาพหน้าจอ (link DEV, link Figma หรือ mockup ที่ dev ทำก็ได้) แล้วบอกว่าเป็นระบบแบบไหน และจะทำเล่มไทยหรือ EN/TH ถ้าต่อยอดจาก product ที่มีอยู่แล้ว บอกด้วยว่า spec หรือ KB อยู่ที่ไหน

## Before starting

Find this project's latest BRD first, an unfinished draft or one already sent: a new version always continues from that file. The same customer's BRD for another project is a source (company names, logo, what was agreed there), not the file to start from. Never start from another customer's book, even with the names changed: pictures, captions and file properties carry the old customer's data along. Say which file you start from. When no BRD came with the request, ask in the first round whether somebody else on the project already has one, so the project doesn't end up with two books; without an answer, start from the blank template and say so.

Settle the decisions that change the build in one short round, and skip anything an earlier BRD for the same customer or template already settles.

| Decision | Options |
|---|---|
| Base | This project's own BRD, the team's template, or one of the three blank ones in `assets/` (see `references/word-book.md`): web system (English) · approval workflow (Thai) · system connected to another one (Thai) |
| Language | Bilingual EN/TH, paired; Thai with English terms in headings; or English only. The kick-off minutes often settle it ("all deliverables in English") |
| Requirement IDs | `BR-001` with Priority and Source on every row; or `FR-01` tables with a Priority column. Priority is the BA's call: leave `[Must Have]` in brackets until it is confirmed |
| Spine of the book | Role × status × event (workflow systems); or flow × screen, with per-form field lists in a separate document (projects with many forms) |
| Open items | A section in the book with Owner and Status; or tracked outside it |
| Output | The Word .docx (and PDF) goes to the customer; team knowledge stays in a separate one-file-per-feature KB |

With no earlier BRD for this project, ask whether the team or the customer has a template of their own. When there is none, start from the closest of the three here. When none is close, borrow the look of one (cover, version table, headings, table styles), and build the skeleton of Phase 2 in place of its chapters (`references/word-book.md` says how). The rules in this skill win over any template or outline, including the sections Phase 2 leaves out.

A form that goes through approval has its own playbook, also when its data comes from another system: read `references/approval-workflow.md` before planning it.

## Phase 1: collect and digest the sources

Keep a source register in the project's `sources.md`: a short dated code (`KICK-1201`, `MOM-1222`, `REC-1222` for a recording, `PPT-1222`, `DEV-1223` for what the system showed that day), file, type, date, and what it is good for. Sources answer different questions:

| Source | Gives |
|---|---|
| Requirement gathering | What the customer wants, raw |
| PMO minutes in date order | Decisions as they changed over time (always check the date) |
| User journey | Flows, edge cases, phase limits |
| Figma or a mock-up | Which fields a screen has, but not their rules |
| The real system, if any | What actually works today. If it differs from the design, describe the system and log the difference as an open item |
| BA / domain owner | Rules nobody wrote down |

- Summarise by topic, e.g. everything about the Back Office: login and MFA, users, permissions, approval routes, master data. The topic list becomes the section skeleton.
- Fix misheard proper nouns from transcripts in the first file (the system name or the customer name often comes out wrong) and keep the correction for the rest.
- A later decision replaces an earlier one when the person who made it had the authority to. Move replaced logic to a **Superseded** list with its source and date instead of deleting it.
- With several sets of minutes for the same meeting, base the work on the most detailed one and answer only from what the documents say. Remove anything added because "good minutes should have it".
- Meetings: read the transcript, together with the summary note when the tool made one. Figures and statuses follow the official slides, and the "matters to follow" table is walked row by row instead of concluding from the transcript.
- Several versions of one file: the highest number isn't always the latest. Compare the number, the date in the name and the date the file was last saved. When they point to different files, use the one saved last and tell the BA which one that was.
- A deck can hold hidden slides and speaker notes. Read them, but as draft material: what stands nowhere else becomes a question.
- Pull out the frame of the work: phase scope, the sign-off date, and who owns UT, SIT and UAT.

## Phase 2: structure and model before writing

- When the project builds on an existing product, start from what that product already does. A new customer's book is three things: the standard features of the modules in scope, this customer's settings, and what the customer asks for on top.
  - **Standard:** what the spec pages or the KB have. Cite them as the source and write it as it is. It needs no customer document and no `[TBC]`. A translation file or the front-end code doesn't count: use it to check the name of a button or field, not to find features.
  - **Settings:** values and choices that differ from customer to customer (how people sign in, two-factor codes, terms to accept, who reviews, approval limits, expiry days). Put them to the BA as one list to tick, not as scattered questions.
  - **Added:** from the requirement deck and the minutes. It keeps `[TBC]` until it is settled, and what the kickoff scope doesn't cover is a possible CR.
  - **Neither the spec nor the KB has it:** then it isn't standard, however ready it looks. It was built for one customer, so it stays out of the standard part, out of the list to tick and out of the templates. When this customer asks for it, it is Added. Ask the BA whether every customer should have it, and note the question in `open-questions.md` with the tag `KB`. If the answer is yes, the spec or the KB is updated first; from then on it is standard.
  - At hand-over say how many requirements there are of each kind, so the BA reads Settings and Added first.
- A system built from scratch has no Standard: every requirement needs a source from this project, and a usual behaviour of such systems ("a draft can be edited") is a proposal for the BA until somebody has confirmed it.
- Skeleton: Scope → Status and business rules → requirements by module → NFR → Roles → Master data → Assumptions and risks → Acceptance → Open items. A customer's book or a template keeps its own chapters. Every new fact needs a place to land; if it has none, the structure is wrong.
- Leave out a References & Notation section (เอกสารอ้างอิงและสัญลักษณ์ที่ใช้) and a Traceability Matrix (ตารางตรวจสอบย้อนกลับ), even when an earlier BRD or another outline has one. Each requirement row already carries its Source, and the source register stays in the project's `sources.md`.
- Walk the use case diagram, not the feature list: every role × every status × every event, listing the combinations no source answers. Those are the gaps and questions, and this is where rules like cancelling, delegation, editing after submission, link expiry and the notification matrix come from.
- Get the model right first (information architecture): merge what is one topic (audit trail with action history, two ways to sign in with SSO), put features under the right parent (signed-in devices under user settings), and treat external systems as alternative flows, not actors (an ERP is not an actor).
- Separate the system state from what each role sees. One state can carry different labels: the requester sees Pending Approval, the approver whose turn it is Action Required, those before them Approved. For every "new status", ask whether it is a system state or a label for some roles.
- Diagrams: use case diagrams in draw.io (multi-page, generated with Python and ElementTree, with stick-figure actors); flowcharts in Mermaid, which has no stick-figure actors.

## Phase 3: write the requirements

- Each section pairs a **narrative** (why, for business readers) with a **requirement table** (what, testable by dev and QA).
- One requirement = one rule: `ID | Requirement (EN) | ข้อกำหนด (TH) | Priority | Source`, or the `FR` columns the book already has. Requirements added after review get a letter suffix (BR-015a, FR-22a), so numbers that others already cite never move; while nobody outside the team has seen the book, take the next number. Fill a gap in the numbers only when you know why it is there. What always happens together in one action (a reason box, the status it leads to) stays in one row. Emails and notifications go into the notification requirement as a list of events, not into every action's row.
- Write what the system does **not** do as clearly as what it does: phase limits, disabled options, fields locked on edit, integrations not included. At UAT, anything not written down as "not done" is read as "done".
- Compare the template's words with this project's own screens and rules: button and field names, the columns and statuses of a list, what can be edited, who gets which email. The template describes a usual system of its kind, and this project's own screens can differ.
- Stay at requirement level: no colours, button positions, or words like "dashboard" for a screen that isn't one, so a UI change doesn't force a BRD change. Condense parts that drift into implementation detail. The book covers what this project uses, not every feature the product has: keep the template's chapters, and leave field lists, error messages and API detail to the form manual, the spec and the integration specification.
- Screen-driven BRDs describe each screen with a picture, one short paragraph and a table of two headings: Menu Description (number, cropped control and its name) | Explanation. Conditions go into the Explanation, not into a third column.
- Pictures of screens: a BRD is often written before the screen exists, so suggest what the project has and let the BA pick: a capture from DEV or UAT (`ba-screen-capture`), a Figma frame, or a mock-up the dev team made. A mix in one book is fine. Read the names in a design or an old capture before using it: sample rows often come from another customer's project. Cut that part away or take another picture. For a picture that isn't the running system, suggest a short note in the caption ("Proposed UI", or the team's own words), so the customer doesn't take it for finished; whether to add it is the BA's call.
- Acceptance criteria point to requirement ranges and the flows to test, and are updated whenever the requirement count changes.
- Open items: `# | Section | Question | Owner | Status`. Add what the system showed next to the question when a test answered part of it. Each one also gets a line with the same ID in `open-questions.md`; questions the customer shouldn't read stand only there.
- Check what the system claims against the laws and standards it cites. Where the design might not meet a cited condition, raise an open item for legal (or the owning team) to review before sign-off; don't decide it yourself. Topics the BA keeps between themselves and the customer stay out of decks and training material unless the BA says otherwise.

## Phase 4: gap analysis and revision

- Source-to-requirement mapping: take every decision sentence from each set of minutes and find the requirement that covers it; if none does, that is a gap. Do this from the first draft, not just before sign-off. It is a working check kept in chat or the workspace, never a section of the book.
- Present gaps and changes as numbered items, each with the reason, where it goes, the current text and the proposed text, so the BA decides from real wording. Mark business decisions "ต้องตอบก่อน". "check…", "เช็ค…" or "จะแก้ยังไง" means report only; change files after "แก้เลย".
- Reviewer comments: analyse each one first. Keep text the BA wrote that way on purpose, and give the reason.
- Ripple: after every change, list every place that refers to it (status tables, the notification matrix, appendices, role definitions, the requirement count in the section intro in both languages, acceptance ranges, section and figure numbers) and update all of them. The most common BRD defect is not wrong data but two places that disagree. `python3 scripts/book.py check FILE` finds the mechanical ones.
- Language, in three passes: grammar → business register → remove AI tells (the words below are enough; the `humanizer` skill helps where it is installed), with technical terms pitched so the customer's PM can read them, and the Thai version paired. Avoid "ensure", "serves as", "operationalized", "designed to", "key events", em dashes and padding in threes. The BA compares their own draft with Claude's; nothing is accepted wholesale.
- Before a review meeting, offer a client-side check: Claude plays the customer's senior PM who signs off, reviews user goals, professionalism, clarity, business constraints and visual consistency, and returns an executive summary (would it pass?), critical gaps (questions the PM will surely ask) and suggested improvements.

## Phase 5: the Word file and delivery

Load the `docx` skill, then follow `references/word-book.md`: which template, how to add sections, tables and pictures without losing the look, the contents page, and the customer's copy. In short:

- Agree the content in chat first when it changes rules ("แก้เลย" with the content given is that agreement); then apply it to a **new version file** in one scripted batch with `scripts/book.py`. Never edit the previous version, and never use regex on the XML.
- Every version gets its own number everywhere at once: file name, cover, version table with a line that says what changed.
- Before sending: `book.py check`, `fonts.py`, `book.py toc`, validate, render to PDF and look at the changed pages, then `check_copy.py` on the customer's copy.
- Files don't carry over between sessions: find the latest .docx in the project folder or ask for it, and return the edited file every round.
- Styling follows the customer's or the team's template; otherwise keep the look of the blank one (TH Sarabun New).

## Standing questions

| Situation | Ask |
|---|---|
| A new field on a screen | Which source gives this field's rule? |
| Two sources disagree | Which is newer, and who decides? |
| A "new status" | A system state, or a label for some roles? |
| A feature is written | What does the system not do in this phase? |
| Neither the spec nor the KB has the feature | Only for this customer, or for every customer? |
| One sentence changes | Where else does the book refer to this? |
| The system claims a law or standard | Does the design really meet that condition? |

## After sign-off

- Keep team knowledge out of the BRD: one file per feature in the KB, every rule with its source. Proposed KB text and product questions go to the KB owner through `open-questions.md` with the tag `KB`.
- Carry on with `feature-spec-compiler` (a spec per feature that needs one), `ba-jira-ticket` (tickets), `ba-browser-test` (test cases and runs) and `ba-user-manual`. Hand over the BRD version, the requirement IDs and what is still open.
- At the end of the project, offer a short retrospective (what made this BRD work, what came too late) saved as a .md for the next project.
