---
name: ba-user-manual
description: "Plan, write and build a user manual (คู่มือ) in the team's PPTX or Word template from screens of the real system: contents in user order, shot list, A/B/C/D callouts, captions EN/TH, R/O/C/D field tables, checks, PDF, updates, handover. Use for ทำคู่มือ, เขียน user manual, คู่มือผู้ใช้, คู่มือ admin, เพิ่มบทในคู่มือ, อัปเดตคู่มือ, แปลคู่มือเป็นไทย, ตาราง field description, R/O/C/D or เอกสาร training."
---

# BA user manual

A user manual is done when two people can use it without its author: an end user who follows it step by step on the real system, and a teammate who updates it for the next release. Every choice below serves one of those two.

- **Claude**: drafts the table of contents and the shot list, captures screens, writes steps and captions, reads forms into field tables, and builds and checks the file.
- **BA**: signs in, decides which cases go in, checks every image against its steps, answers open items, and decides what goes to the customer.

Reply to the user in Thai unless they write in English. Read `references/house-rules.md` once per session if no other BA skill has loaded it yet.

## Only the real system

Every screen in a manual comes from the running system on DEV or UAT, the same rule as `ba-screen-capture`. A manual shows people what they will see, and a design can differ from what was built, so a Figma export never stands in for a screen.

- A feature that isn't on DEV yet: write its section from the approved rules, leave the grey picture slot, mark the section `[TBC]`, and list it as "waiting for the system". It isn't sent to the customer until the real pictures are in.
- A state that is hard to reach (an expired request, a failed import): ask the BA for a document in that state, or describe it in words and say so in the report.
- When the real screen differs from Figma or the BRD, the manual follows the screen and the difference goes to the open questions.

## Before starting

Look for these on file first and ask only for what is missing, in one round:

1. **Kind of manual**: an end-user guide (requester, approver, or one for both), an admin guide (Back Office), a per-form manual or training document (field tables), or a new chapter or update for an existing guide.
2. **Template**: the latest version of the guide it belongs to. With none, the team's own from `_templates/`, else the blank one from `assets/` (`references/templates.md` says which). The output stays in the template's format (PPTX or Word), because the customer receives the file and the next version starts from it.
3. **Sources**: BRD or spec rules, the product's KB when there is one (so feature names, status labels and rules are worded the same way everywhere), test cases (case list and test data), and access to DEV or UAT.
4. **Language**: EN, TH or both. Both means two files with the same structure, unless the user asks for one bilingual file.
5. **Audience**: the product's generic version or one customer's. A generic guide carries no customer name, logo, email address or customer-only case.

**No BRD?** The work goes on. The live site shows what this system has, a KB how the product behaves, the template how to say it.

1. Look round the site first, signed in with a test account of the role the guide is for: the menus, the user menu, the inbox with its lists, the page where a request is created, and a finished request with its More menu. "What this system has" in `references/templates.md` says what to look for and where. Open and read; save, send or change nothing.
2. Drop, rename and correct from what the screen shows, and note the screen as the source.
3. What no screen shows (limits, what an email says, who may do what) goes to the BA as one list, each point with what the guide says for now. Start with the chapters that don't depend on it.
4. The guide stays a draft until the BA has answered. A KB describes the product, not a promise to this customer, and the template describes a made-up system, so a rule that comes only from there is on that list too.

## 1. Table of contents

- **End-user guide**: follow the order in which users meet the system. Open with what the feature is and what each status label means, then give each task its own section that starts where the user really enters (usually the notification email, not the home page) and ends at the result. Close with the contact-support page. A status the user never acts on is explained in the introduction and gets no step images.
- **Admin guide**: follow the menu, since admins look things up by menu.
- Number sections `N.M`, with suffix letters such as `6.2A` when the template uses them. A section that runs over several slides keeps one title and continues its step letters across them (A–D on the first slide, E–H on the next).
- Leave out negative cases, which belong in test documents, and keep customer-only flows out of a generic guide. Take out template chapters and sections that this system doesn't have; the later ones move up. When only one chapter is wanted for now, keep the cover, the contents, its divider and the contact page, and leave the numbers as they are.

Show the contents together with the shot list, then start; the BA corrects both on the way. Wait for an answer only when the scope itself is unclear.

## 2. Shot list and capture

The shot list is the `manifest.xlsx` defined by the `ba-screen-capture` skill. For a PowerPoint guide `slides.py shots` writes it from the template: every picture in order, with the callouts and captions it has there. The template's pictures are drawings of a made-up request portal, so take them as the list of moments to show: shoot that moment on the real system, give the places of the callouts anew and put the real names in the captions. For a Word manual, or a system that works in another way, write it yourself: one row per image, each action split into states (before click → modal → alert → result; long forms as top and bottom), screens already shown earlier referenced instead of re-shot, and every row's test data gathered into one mock-data list to prepare before capture. Load `ba-screen-capture` and follow it.

The `note` column says what needs care. `by hand`: emails, sign-in pages, PDF and Excel windows, which the browser pane can't give. `before the code is typed`: windows with a password, PIN or code box, sharp in the pane as long as the box is empty. Give the BA the first list at the start, so they take those pictures while they sign in and test.

Settle the route when you show the shot list; the blank guides have 40 to 50 pictures, and a system with many functions can need 150 or more:

- **A chapter or a few screens**: Claude shoots in the browser pane, about a minute a picture. Go chapter by chapter: shoot, build, check, send that draft, then the next.
- **A whole guide, or the same guide for several customers**: one Playwright script on `ba_browser.py` that the BA runs. Look at the screens in the pane first for the names of buttons, write the script a chapter at a time and keep it in `07_manual/`. When several customers run the same product, the next one needs another address, other names and other test data, not another script.

Reuse pictures from the BRD, the test run or an earlier manual when the role, status, build and language are still right. A test run and a manual can share one capture pass: evidence images keep their case-ID names for `ba-browser-test`, and manual images take section names.

## 3. Steps and captions

With a template or an older guide, its text is the starting point: keep what is true here, and find what isn't. "What this system has" in `references/templates.md` has the questions to settle first (how people sign in, drafts, returns, substitutes, exports, menus) and four passes: what is left of a dropped feature, names that differ from the screen, limits to confirm, and what is missing. Without a source, neither the template nor another customer's guide proves a rule for this customer.

Write captions in the manifest (`caption_en`, `caption_th`), and every other changed text in `texts.xlsx`, not in code, so someone who doesn't code can fix the wording and rebuild. Captions the BA wrote stay as they are: fix a label that doesn't match the screen, and propose the rest.

- A caption says what the user clicks or sees, not what the system does inside. A spec says "Resubmit resets the approval route and creates a new version"; the manual says "Click **"Resubmit"**. The approval starts again from the first approver".
- One letter per action or check, in the template's style: Click **"Approve"** to open the confirmation window. Button, menu and tab names are bold, and `**` in the manifest marks anything else that should be. Two actions in one picture are two letters, with ` | ` between their texts in the manifest.
- Copy button, menu, field and status names from the screen word for word, in quotes, with the same capitals.
- Point to other sections by number and title ("see 4.2 Approve a Request") instead of repeating their steps.
- When no source says how something works (who receives the email, where a button leads), describe only what the screen shows and add an open item. Never invent behaviour, and mark anything inferred as inferred.
- Thai captions use the labels the system really shows in Thai mode, and the names of features as the project's other documents have them.

## 4. Field reference tables

For per-form manuals and training documents, read each form on the screen and build one table per screen. In the Word templates the columns are **Field Description** (number and field) · **Explanation** · **R/O/C/D**; as a plain table:

| No. | Field | Description (TH) | R/O/C/D |
|---|---|---|---|

- **No.** restarts at 1 on every screen. **Field** is the label exactly as shown.
- **R** required, **O** optional, **C** conditional (state the condition), **D** display only.
- The explanation says what to fill in, where a value comes from, its format and its limits. No extra columns.
- Use Buddhist Era (พ.ศ.) dates where the form uses them, as custom forms usually do.
- A rule the screen can't show (a validation, a condition) goes in as `[TBC]`, never as a guess.
- `cap.fields()` in the capture helper lists the fields of the form on the screen with type and required mark; compare it with the customer's own form.
- When the user only wants the table, give a Markdown table to paste into Word; otherwise write it into the template's table.

## 5. Build the file

Work on a copy and never edit the user's original. Load the `pptx` skill (or `docx` for a Word template), then follow `references/templates.md`, which has the scripts for both formats.

- Build with a script that reads the manifest, so every later fix is "edit the manifest, rebuild". Script, manifest, images and finished files all sit in `07_manual/`, with relative paths.
- **Keep the look of the template on every slide.** A finished guide differs from it only in pictures, callouts, captions and the customer's details. Don't restyle, move or resize anything, and don't rebuild a slide from scratch when the template has one like it. The team's own name, logo and colour go into its template once (`scripts/brand.py` of the `ba-agent` skill), not into each guide.
- Callouts come from the manifest and follow the template: a dot at the element, a line to its letter beside the picture, a dashed frame around an area, and the hand on what gets clicked (`click=B`). Raw images stay clean so they can be reused.
- Keep image aspect ratios. Shoot at the size the template uses (a 1440×1024 window for the PowerPoint guides), so pictures fill their place.
- **Adding a chapter to an existing guide**: insert it at its section number, renumber the later sections in slide titles, divider graphics and cross-references, remove empty draft slides, and recompute every page number in the contents from the real slide order, even the numbers that look right.
- **Thai file**: the same slides and boxes. Every text in the templates names a Thai font, and longer captions push the next ones down by themselves. Look at titles, tables and the texts beside pictures again, because Thai lines wrap differently.

## 6. Check before sending

1. Render to PDF and look at every slide or page that changed (contents, dividers, each content slide) next to the template: callouts point at the right element, letters run in order, no text overflows, and nothing moved that shouldn't have.
2. Every manifest row is used and every image the build refers to exists. A capture folder that gets another name is enough to lose pictures.
3. The data makes sense: real dates, totals that add up, the same button and modal names across the whole book, masked names and ID numbers, no customer name in a generic guide.
4. The wording matches the real screen and the project's other documents, no sentence speaks of something this system doesn't have, and nothing in `[brackets]` and no grey drawing is left. A `[TBC]` may stay while the book is a draft, listed in the report; with one in it the book isn't ready for the customer.
5. `python3 scripts/check_copy.py FILE --words "…"`, with the names of other customers in Thai and English separated by commas, finds names, comments, notes, hidden slides and leftovers in the file itself.
6. Write the numbered list of points to confirm before the customer sees it, each saying what the manual assumes for now. The limits no source confirms are on it.

## 7. Deliver and update

- Follow the guide's existing file-name pattern and bump its version; a new guide is `User_Guide_ABC_EN_D1.0.pptx` or `UserManual_ABC_Requester_TH_D1.0.docx` (ABC is the customer; without it when the guide is generic). A PowerPoint guide has no version table, so what changed goes into `STATUS.md`. Send the PPTX (or DOCX) with a PDF; export slide images only when asked.
- After customer review, fix from their comments and keep the version trail (D1.0, D1.1, final).
- **Next version**: start from the last final, reuse its images and re-shoot only the rows whose screens changed, found by comparing the old manifest with the new one. Most images usually stay.
- When the team keeps a KB, a finished manual is a source for it: offer to list new or changed behaviour for the KB owner (`open-questions.md`, tag `KB`), citing the manual.

## Handover

Before KT, or before sending the working folder to anyone:

- Send the manual, the manifest, the images, and the build script with what it needs: a copy of `slides.py` or `book.py` and the template it starts from. Never send a whole automation folder or a zip of it: `.env`, `*credentials*.json`, mailbox tokens and old login-state files (`.auth-state*.json`) travel with it. If one was ever shared, change the password and revoke the token.
- No password belongs in a script, a manifest or an environment file. Whoever runs a capture signs in themselves.
- Replace machine paths (`/Users/<name>/...`) with relative paths or a config value, and keep source images inside the project folder.
- Captions stay in Excel, not in code. Test ID numbers are generated in code, not fetched from outside websites.
- Note each chapter's capture date, environment and build, so the next update knows what to re-shoot.
- For the KT itself: which manual, who was trained, when, and what is still open. "Trained" needs a date and names.

## Report back

Lead with the file or files and the slide or page count, and say whether they can go to the customer. Then follow "Handing over" in `house-rules.md`. For a manual that includes each chapter with its capture date, the rows still open and why (needs data, needs a sign-in, not built yet), and what the manual assumes for now, numbered, for the BA to confirm.
