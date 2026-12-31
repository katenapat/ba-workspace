# Forms with approval: how the book gets made

For a BRD where someone fills in a form and approvers approve, return or reject it: purchase requests, leave, expense claims, memos, contracts for review. Base: this project's own book or the team's template, otherwise `assets/BRD_Approval_Workflow_Template_TH.docx`. When the data comes from another system, start from the integration template and bring the approval chapter in (`word-book.md`).

The template holds the usual steps only: save a draft, preview, submit, read and approve in order, return with a reason, resubmit, reject, cancel. Compare each of them with this project's own screens, or with the flow the customer agreed when there are no screens yet, because every system does them a little differently. The finer rules aren't in it (limits, which fields lock when the requester edits, who approves first, how a table is filled): take those from the same screens or ask the BA.

## Order of work

1. **Set up** the project folder: `STATUS.md`, `sources.md` with short codes, `03_brd/manifest.xlsx`, `03_brd/images/`. Add a line to `STATUS.md` after every step, so another session can go on from there.
2. **Read** the scope in the kickoff deck, the solution design, the minutes, the product's KB if there is one, and the Figma flow. List where they disagree.
3. **Draft D0.1** from the documents: scope, roles, both flows, FR rows with their source, open items. Pictures stay grey.
4. **Get the pictures.** DEV gives the most, because it also shows how the system behaves: capture it with `ba-screen-capture`, and agree the test accounts, one form, and two or three test requests with the BA first (list below). When the screens aren't on DEV yet, ask for the Figma link or the dev team's mock-up and go on with that; changing them for captures later is the BA's choice. Every new picture gets its row in the manifest. A few pictures that the BA hands over with a note need no manifest: use them and the positions in the note.
5. **Write from the screen.** Put the pictures in, correct each table to what they show, and turn every difference between DEV and the design into an open item that says what DEV did.
6. **Per-form field lists** go into a separate document (a user manual or appendix file: No. | Field | Description | R/O/C/D), not into the BRD. `cap.fields()` in the capture helper reads a form's fields from the screen; compare with the customer's own form.
7. **Check and deliver** as in `word-book.md`: new version file, version table, contents, render, customer's copy, PDF.

## Test requests that cover the flow

| Request | Path | What it gives |
|---|---|---|
| A | Draft → preview → submit → approve | Draft, Pending Approval, the submit dialog, the approve dialog, Approved |
| B | Submit → return with a reason → requester edits → resubmit → approve | Returned, the requester's edit page, the status after resubmitting, the full action history |
| C | Submit to an approver who is **not** the requester → reject with a reason | The approver's real menu, the reject dialog, Rejected |

- Use a separate approver account at least for C: a requester who is also the approver often gets another menu, with Cancel in place of Reject.
- Reopen the request from the list before reading its status. Right after an action the open page can still show the old one.
- Name test requests by purpose and list them, with their final status, in `STATUS.md`. Don't delete or cancel them without asking.
- Approvers on phones: shoot at phone width (375×812).

## Screens to cover

| Part | Screens and states |
|---|---|
| Requester | Request list · new request (empty and filled, full page) · a table in the form, when it has one · approvers (empty, filled) · preview · submit dialog · draft in the list and its edit page |
| Approver | Request detail while waiting · the menu of further actions · approve dialog and the approved request · return dialog and the returned request · reject dialog and the rejected request · action history |
| Both | Status filter with all values · email notifications |

## Questions that usually stay open

Ask what this customer chooses, in one batch, and only what the sources don't answer:

- Forms: how many, whose wording, which fields are required, which are calculated, where each value comes from, who signs off each form. Many forms: list them in a section of their own, or in the form manual.
- Master data: where company, department, division and users come from, and how they get into the system.
- Sensitive data: which fields hold it (account or ID numbers, salaries), and who may open those requests.
- Files: types, how many, size per file and in total; which attachments each form requires.
- Approvers: where they come from for each form (the requester chooses, a route an admin set, another system), by order or all at once, by amount, how many, and what happens when an approver is away or has left.
- People to inform: who gets the finished request, and is that someone outside the company?
- Cancel and expire: who may cancel, in which statuses, and how many days a request has before its due date.
- Devices: do approvers work on a computer, a phone or both?
- Notifications: who gets which email or push at each status.
- The finished document: does it show every approval, return and reason?
- Integration: which status sends data to another system, and what happens when that fails.

A wish that goes beyond the usual steps (approvers who change the form, people in copy, a saved list of approvers, rows pasted from Excel, approval inside another app) gets its own questions and, on an existing product, counts as Added: ask the BA whether every customer should have it.
