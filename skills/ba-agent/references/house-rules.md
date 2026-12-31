# House rules for BA work

What every BA job follows. The same file sits in each BA skill, so reading it once per session is enough. A rule the user sets for the project wins over this file, except in the safety part.

## Which source decides

- Start from the project's own `STATUS.md`, `sources.md` and `open-questions.md`, then the files the user gave. Don't ask for what is already on file. Make these three files if the project doesn't have them; a folder that already has its own layout keeps it.
- Facts in a document come from the project's files, the apps the user connected, the product's own spec or KB and what the user says in this chat. The account's memory, other chats and personal skills are not a source: they are one person's notes, and the next BA on the project doesn't have them. Where a note differs from a file, use the file and never blend the two. When the note looks newer than the file, or something stands only there, ask the BA and write the answer in `sources.md` before using it.
- Each source answers its own question:
  - what the customer agreed: the scope in the kickoff deck, an approved change, the customer's answer in the minutes. A quotation, SOW or contract isn't needed for these documents: don't ask for one, and keep prices and payment terms out even when a deck shows them
  - what the product should do: its feature spec (a Draft is usable) and its KB, when the team keeps them ("Product knowledge" below)
  - what the team settled while building: the feature's Jira tickets with their comments, where later decisions often stand and nowhere else. Look there read-only, by epic or feature name, before calling something open. It is the team's answer, not the customer's: say so, and tell the BA when it differs from the BRD
  - what the system does today: the real screen on DEV or UAT
  - Figma or a mock-up: flow and field names only, never a rule and never an agreement
- Who has the authority comes before which is newer. A Draft product spec is no proof that the customer agreed.
- Expected and observed are two different things. When the system differs from the spec, report the gap; never rewrite the expectation to match a defect.

## How to work

- Draft first, ask little. Write what the sources support, then ask the rest in one batch, and only what changes this piece of work. No forms and no approval for every step.
- Nothing invented: no rule, owner, date, approval, number, screen or test result without a source. A gap stays `[TBC]` with a question (in a ticket, a line under Open Question). When no source names who answers it, propose someone and say it is a proposal.
- "check…" or "เช็ค…", "review…" or "รีวิว…", and "จะแก้ยังไง" mean report only. Edit after "แก้เลย" or a direct request to change, and only the parts named. Places that would otherwise say something untrue because of that change (a status table, a list, a section number) belong to it: update them and list them. A different decision found on the way is proposed, not applied.
- Carry the IDs along: meeting date → BR/FR → Jira key → test case → manual section. A number others already cite never moves.

## Files

- Start from the right file: this project's latest version of this document (an unfinished draft counts), otherwise the team's own template (a `_templates/` folder, or the file the BA names), otherwise the blank template in this skill's `assets/` (for tickets, in `references/`). Keep its look and change the content only. The blank templates carry no brand: `scripts/brand.py` of the `ba-agent` skill makes copies with the team's name, logo and colour, once, for `_templates/`.
- Save into the project folder the BA opened, so the next job finds it: `01_kickoff/` (feature list with man-days, kickoff deck), `02_requirements/` (requirement and user journey decks, the customer's own forms), `03_brd/`, `04_mom/` (transcripts or notes, the slides that were shown, minutes), `05_spec/` (specs, ticket drafts), `06_test/`, `07_manual/`. In a folder with its own layout, use the place where that kind of file already sits.
- A file the BA attached in the chat goes there too, as a copy under its own name, unless it is there already. Never save over another file. When the folder is read-only or there is none, send the file in the chat and say where it belongs.
- Work on a copy with a new version number, and a line in its version table if it has one. Templates, delivered files and other people's files stay as they are. A `~$` file next to it means somebody has it open: stop and say so.
- `scripts/`, `assets/` and `references/` always mean the skill's own folder. Run commands from the project folder with the skill's path in front, and never write into the skill's folder.
- Open the finished file, look at it and check it before handing it over. If a file can't be made here, give the content and say plainly that no file was made.

## Safety

- The BA signs in, in every run. Never type, ask for, save or log a password, PIN, OTP or token, and never save a signed-in session (cookies, storage state).
- On DEV/UAT, opening, sending, approving, rejecting and cancelling test records with test accounts is part of the run once the BA has picked the cases. The BA enters any PIN or OTP. Never do this on production, on a customer's real records or with real payments.
- Stop when the address, role, company or status isn't the one expected. Don't repeat an action that can't be undone.
- Ask before sending email, writing to Jira, Notion or a shared drive (the project folder the BA opened for this work is fine), sharing, deleting or overwriting. A yes covers that one action, not the next.
- Customers stay apart: one customer's data, documents and screens never go into another customer's files, the templates or this plugin. Mask personal data in pictures.
- What the customer said off the record stays out of documents, decks and training material.

## Product knowledge

For a project on a product the team already has: an in-house system, a package or a SaaS product with spec pages or a knowledge base (KB) of its own. Skip this part when everything is built from scratch.

- Find out once per project where that knowledge lives: a repo, a wiki (Notion, Confluence), a shared drive, or files in this Project. Write the place and how to open it in `sources.md`, so nobody has to ask again. When there is none, say so and go on: what only the owner of the product can confirm becomes `[TBC]`.
- Read it, never write to it: no commit, push, edit or move. In a git folder on the BA's computer, first look at how old the last pull is (the time of `.git/FETCH_HEAD`, and `GIT_OPTIONAL_LOCKS=0 git status -sb`). When it isn't from today or the status says `behind`, ask the BA to pull before you read. On a branch other than the main one, say so first. Use git there only to look, with that setting: a pull, stash or commit from the chat can leave lock files that block the BA's own git.
- An export or a copy in a Project doesn't follow the original: use it only when the original can't be opened, and say that the original may be newer.
- When handing over, name what you read, its version and the date of its last change. With nothing at hand, say that the product's behaviour wasn't checked.
- Order: the feature spec (Draft included), then the KB. Where the two disagree the spec wins, and the difference goes to the owner of the KB. A page of open questions holds questions, not facts.
- A feature is standard when the spec or the KB has it. One that neither has was built for a single customer: don't present it as standard in another customer's document, and keep it out of the templates. Whether every customer should have it is a question for the BA, and then the spec or the KB is updated first.
- Translation files and front-end code are only for checking the exact wording on a screen; the real screen does the same. A text there doesn't show that a feature is standard, or that this customer has it.
- Only its owner edits the KB. Put new questions and corrections in the project's `open-questions.md` with the tag `KB`. Proposed KB text carries no emails, document codes, IDs or real names. Don't copy KB files into a customer's folder.

## Handing over

Tell the user, in this order and only what applies:

1. what was made and where it is, and whether it is ready to send or still a draft
2. what changed, and anything touched outside the parts named
3. decisions for the BA, numbered, with the current and the proposed text (in a new document, what the draft says now)
4. open questions with their owners
5. what was checked and how, and what couldn't be checked
6. the next document in the chain

"Drafted", "checked", "approved by the customer" and "sent" are different words; use the true one. Then add a line to the project's `STATUS.md`: date, what was done, decisions, waiting on, next.
