---
name: ba-browser-test
description: "Write or review test cases from flows or BRD rules, or run the chosen cases on a real DEV/UAT site in a browser, capture evidence, record Pass/Fail/Pending with actual results in the test case workbook, then summarise and draft Jira bugs. Also turns stable cases into Playwright scripts. Use for รันเทส, เทส UAT, เทส DEV, automate test, test script, test case, เก็บ evidence, อัปเดตผลเทสลง Excel, retest a fix, or closing UAT cards in Jira."
---

# BA browser test

Two different jobs share one workbook: **writing** the cases, and **running** them. Asked for cases, write cases and run nothing. Asked to run, run only what was chosen and don't rewrite the cases on the way.

The test document is itself the deliverable: someone who never talked to the team must be able to run any case from its row alone and judge the result. Run cases the way the customer will, keep evidence for every result, and record it so anyone can see who tested what, when, and what happened.

Reply to the user in Thai unless they write in English. Read `references/house-rules.md` once per session if no other BA skill has loaded it yet, and `references/workbook.md` before touching a workbook.

## Ground rules

- The BA signs in, in every run. Never type passwords, PINs, OTPs or tokens, never store them, and never save a signed-in session.
- On DEV/UAT, opening, sending, approving, rejecting and cancelling test records with test accounts is part of the run once the BA has picked the cases. The BA enters any PIN or OTP. Never do this on production, on a customer's real records or with real payments.
- Stay inside the test set: do the actions a case calls for, on the documents and accounts named for testing. Ask before any step that can't be undone and that the case doesn't call for. Opening a document can already change it (Viewed, read receipts), so open only the ones named.
- Posting a Jira comment, creating or moving a card, or sending an email happens only after the user says yes to that exact action, and only within the scope they named (for example one epic, not the whole release).
- Expected results come from the agreed rule, actual results from the screen. When they differ, that is the finding; never change the expectation to match what the system did. A BRD that is still a draft is good enough to write cases from (say so in the report); something seen only on DEV is not a rule and stays `[TBC]`.
- Check the latest decisions before proposing anything. A screenshot from an older build doesn't prove how the system behaves today.

## Inputs to gather

| Input | Used for |
|---|---|
| Test case workbook: TS (cases) and TD (test data), with the `Ref_…` sheets for users, documents and statuses | What to run and how to judge it |
| Environment URLs (web portal, back office; DEV or UAT) | Where to run. Not needed for writing cases |
| Test accounts per role | Who performs each step; the user signs in |
| Test documents and data | Named after what they are for, so the names line up across cases (`AP03_Submit-Return-Approve`) |
| BRD, feature spec, product KB, user manual | How the flow should behave. When Claude's picture of the flow seems wrong, read these instead of guessing |
| Jira epic and tickets | Acceptance criteria and known bugs |
| `STATUS.md` | Running log of results, decisions and pending items. Create it if it's missing; in a new chat, read it before anything else |

## Writing or reviewing test cases

When asked to write cases from a flow (BRD rules, a spec, a Figma flow board) or to review a set:

1. Look at the cases that exist first and reuse or change them. A case is the same when its purpose, role, starting status and expected result are the same, whatever its title says. Existing IDs stay. DEV and UAT share one set of cases; only the environment, the date and the results differ.
2. Each case stands on its own: a name in the project's language plus the alias of the test user (Approver1, never the account), steps that start at login and skip nothing (or a precondition that says who is signed in and where), test data in TD, an expected result that can be checked, and its source. A document that only moves one way (approved, rejected, cancelled) gets its own row in `Ref_Test_Document` with the status it must start from; where one case hands its document to the next, the precondition says so.
3. Test data lives in the reference tables and is not repeated in the steps; changing a test user should mean one edit.
4. Where data comes from another system, the expected result compares with that system ("ตรงกับข้อมูลในระบบ HR") rather than inventing format rules. Whether the source value itself is right is a question for the BA.
5. Each rule is checked in one place: end-to-end cases don't re-check what a dedicated case already covers.
6. Every case answers two questions: what risk does it guard against, and can it really be checked in this system? Rework or cut the ones that can't answer both; the number of cases is not a measure of quality.
7. Every expected line needs a source of its own. A default value, a message or a label that only the draft spec mentions is not a rule yet. A rule nobody has settled keeps `[TBC]` in the expected result, and the case is marked Pending in Definition Status with its question in `open-questions.md`.
8. When the site can be reached, open each screen once before marking its cases Ready. That shows what a BRD leaves out: fields that depend on each other, an extra choice before an upload, a list that is empty on DEV. What you see corrects the steps and preconditions, never the expected result.
9. Before handing over, go through the source once more, rule by rule: every acceptance criterion, business rule and required field has a case, and where the system must refuse something there is a Negative one. Name whatever has no case, and why.

A set handed to the customer starts with every status blank, which means Not Run. Pending is for a case that was run and can't be judged yet. The customer gets a run copy with only Ready cases in it.

For forms with approval, `ba-brd-authoring/references/approval-workflow.md` lists the three requests that cover the flow.

Once a path passes manually and stays stable, turn it into a Playwright script; keep flaky steps and anything that needs human judgement manual.

## Where to run

- **Claude's built-in browser**: the default for internal DEV/UAT sites. It runs on the user's computer, which can reach them; the cloud workspace can't. If the `built-in-browser` skill is listed, load it first.
- **Claude in Chrome**: when the user's own Chrome or SSO is needed.
- **Playwright** (`scripts/ba_browser.py`): regression, many cases, negative cases in bulk. It opens a window the BA signs in to, so the BA starts it from their own Terminal or Claude Code; the shell Claude reaches through the desktop app has no screen. Nothing about the sign-in is kept, so a run always starts with the BA present. Keep the scripts in the project, and test evidence in its own folder, apart from user manual images.

## Run loop, per case

Cases that share a document need an order that keeps the data later cases depend on (approve before testing cancel, submit before testing expiry), so plan around one-way steps before starting.

1. Read the row: preconditions, steps, test data (through TD and the Ref tables) and the expected result.
2. Check that the address, role, build, preconditions and data are the right ones, and which account is signed in: note which alias it stands for. If a step needs something outside the browser (a simulated payment, a link that has to expire, someone else's approval), do what comes before it, then write down exactly what the case is waiting for, from whom, and any IDs to send.
3. Follow the steps literally, as written, the way the customer would. A step that can't be followed as written is a defect in the test case: note it and propose new wording rather than improvising.
4. Capture evidence where the expected result describes a state, usually the last screen of each step: masked before the shot is taken (emails come back after every page load), full size, and named `<case-id>_s<step>_<state>.png`, using the `ba-screen-capture` method. For email steps, capture the mailbox if Claude can open it; otherwise mark the step for the user, who can also send a screen recording to take frames from.
5. Judge the result:
   - **Pass** only when every expected line holds.
   - **Fail** with the actual behaviour in one or two factual sentences: what was done, what appeared, what was expected.
   - **Pending** when it was run but can't be judged yet, with what is missing.
   - **Blocked** when something in the way kept the steps from being carried out, with what it is.
   - **Cancel** when the BA drops the case from this round. Blank stays Not Run.
6. Record the status, actual result, tester, date and evidence, and add a line to `STATUS.md`. Note each result as it comes, not at the end of the round.

A step that can't be undone (send, approve, delete) is pressed once. If the screen hangs or the list still shows the old status, wait, reload and look again before concluding anything: a slow success looks the same as a failure.

Re-run a failure once before calling it a defect, when running it again doesn't change the document (a one-way step isn't repeated without a fresh document). When a whole batch fails, suspect the environment first: some UAT servers only run during weekday office hours, and some days they are slow.

## Fails and Jira

- Compare the fail with the BRD rule and the ticket's acceptance criteria. If those two disagree, or neither says what the case expects, the case is Pending until the BA decides.
- Draft the bug with `ba-jira-ticket` (type Bug, split into FE and BE when that's clear), including steps, actual result, expected result, environment, test document and evidence file names. Create it once the user confirms.
- A retest is a new attempt: keep the old result and its date in the row's Remark, and use a document in the right starting status.
- To close UAT, map each card's acceptance criteria to case results, then propose the list of cards to move along with the comment text (`[BA] ผลทดสอบ UAT: …`). Act only on the cards the user confirms.

## Proposing changes

Use numbered items (P1, P2, …), each one independent, with the reason, how many cases and which ones, the current text and the exact text that would go into the file. Mark business decisions "ต้องตอบก่อน". "check…" or "เช็ค…" means report only; edit after "แก้เลย", and only the items chosen ("P1 P2 แก้เลย · P5 ไม่ทำ").

## Report back

After writing: cases per set, how many are Ready and how many wait, the rules that have no case, what has to be prepared (accounts, documents), and the questions that hold cases up, most blocking first.

After a run, start with `Pass x · Fail y · Pending z · Not Run w`, plus Blocked and Cancel when there are any, and how many of the Pass have evidence. Then list each fail with its case ID, a one-line reason and the Jira key; each pending case with what it waits for; and where the workbook and the evidence (a dated zip) are. Say which build and environment, and how many of the cases in the workbook this round covered. `workbook.py report FILE` prints the numbers. After a run in the app's browser, ask the BA to log out there. Where sign-in goes through a separate login page or portal, log out of that too: it often stays signed in after the site itself has logged out.
