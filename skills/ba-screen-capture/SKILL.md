---
name: ba-screen-capture
description: "Capture real screens from a browser (Claude's built-in browser, Chrome or Playwright) as sharp 2x, masked images with callout boxes and a manifest, ready for user manuals, BRD screen tables and test evidence. Use whenever the user wants แคปหน้าจอ, เก็บภาพหน้าจอ, แคป full page, ถ่ายรูปหน้าจอทำคู่มือ, screenshots for a manual, BRD or test case, or a shot list shot on DEV/UAT, even if they only say \"แคปให้หน่อย\"."
---

# BA screen capture

Capture screens from a running system as clean images at twice the screen resolution (2880×2048 for a 1440×1024 screen) that a user manual, a BRD screen table or a test case can use as they are. Every image comes with a planned file name, masked data, callout boxes and its source, all recorded in one manifest, so the steps after capture (building the manual, cropping for the BRD, attaching evidence) never have to guess.

Reply to the user in Thai unless they write in English. Read `references/house-rules.md` once per session if no other BA skill has loaded it yet.

## Only the real system

Shoot only the real system, on DEV or UAT. A design file is no substitute: when a screen isn't built yet, or a state can't be reached with the test data, keep its row open with the reason (not built yet, needs data) and shoot it once the system has it. When the real screen differs from Figma or the BRD, capture what the system shows and log the difference as an open question.

A manual and test evidence take nothing else. A BRD may also use Figma frames or a mock-up from the dev team (see `ba-brd-authoring`): those come in as files and only get their row in the manifest.

Signing in is the user's job, every time. Never type a password, OTP or PIN, and never save a signed-in session: no storage state, no copied cookies, no browser profile kept for later. Reaching a `result` state often means doing the real action (send, approve, cancel, pay): on DEV/UAT that is fine with the test record and test account agreed for it, and the BA enters any PIN or OTP. Ask before an action that can't be undone and that the shot list doesn't already name.

## Pick the route

| Route | Use when | How images reach disk |
|---|---|---|
| Claude's built-in browser (`Claude_Browser` tools) | Default. Internal DEV/UAT sites: it runs on the user's computer, which can reach them; the cloud workspace can't | The session saves every zoom as a file, and `scripts/shots.py` finds them |
| Claude in Chrome (`claude-in-chrome` tools) | The site needs the user's own Chrome or SSO | `computer` zoom with `save_to_disk: true` returns the path; give the paths to `shots.py` with `--files` |
| Playwright, run by the BA (`scripts/ba_browser.py`) | Many screens or long pages, windows with a code already typed in, or a re-shoot every release | The script writes the files at 2x |
| The user, by hand | Login pages, SSO, MFA, identity checks, mailboxes, PDF readers | Ask for the file |

Check which browser tools this session has (ToolSearch) before promising anything. If there are none, say so in one line and offer the other routes. If the `built-in-browser` or `chrome-browser` skill is listed, load it before the first browser step.

Playwright opens a window the BA has to sign in to, so it runs in the BA's own Terminal or in Claude Code on their computer. The shell Claude reaches through the desktop app (`device_bash`) has no screen and can't do this. Write the short script that uses `ba_browser.py`, put both files in the project folder, and give the one command to run; the BA signs in, the script does the rest and forgets the session when it ends.

## 1. Plan: the shot list is the manifest

Capture follows a list and never decides on the fly. If there is no shot list yet, draft one from the manual's table of contents, the flow board or the test cases, show it, and start. Reuse pictures that are still right (same build, role, state and language) before shooting new ones.

- One row = one image. Break each action into states: before click → modal → alert or toast → result. A long form gets one full-page image (`full`), or `top` and `bottom` images when the document needs screen-sized pictures.
- Order an end-user manual the way users meet the system: overview and status labels first, then each task starting from the notification email. An admin manual can follow the menu.
- A screen that already appears earlier isn't shot again. Negative cases belong in test documents, not in the manual.

Keep the list as `manifest.xlsx` (sheet `shots`) next to an `images/` folder, both in the folder of the document they are for (`07_manual/`, `03_brd/`), and use relative paths only.

| Column | What goes in it |
|---|---|
| `page` | Manual section or BRD figure (`2.4`, `c03`, `Figure 4.2`) |
| `case`, `role` | The flow or case, and whose view it is (Requester, Approver, Admin) |
| `slot` | Only for a guide from a slide template: the number on the template's picture (`4.2-02`). `slides.py shots` fills it in, with the callouts and captions of the template |
| `step`, `state` | Order, and `before`, `modal`, `alert`, `result`, `full`, `top` or `bottom` |
| `image` | File name, e.g. `2-4-1-submit-modal.png` |
| `source`, `env` | `real`; DEV or UAT and the capture date. In the manifest of a BRD also `figma` or `mockup`, with the link or who made it |
| `callouts` | Boxes in image pixels, and the one that gets clicked: `A=298,294,916,360; B=2008,246,2448,310; click=B`. In a template row a point `A=x,y` is enough, and `frame=`, `left=`, `box=` keep the template's style. Letters run on through a section: A and B on the first picture, C on the next |
| `caption_en`, `caption_th` | What the user clicks or sees (`Click "Submit" to send the request for approval`), not what the system does inside. One part per letter, separated by ` \| `. The part to print bold stands between `**`; without them the names in quotes are bold |
| `data` | Test data the shot needs (a returned request, 3 approvers) |
| `note` | Why a row is still open: not built yet, needs a sign-in. An open row needs no file name |

File names follow `<section>-<order>-<action>-<state>.png` in lowercase with hyphens, like `03-1-create-full.png`. Test evidence uses the case ID instead: `TS01_TC03_s5_result.png`.

## 2. Open the page and hide real data

1. Ask the user to sign in in the browser pane, then open the page. An empty sign-in page is shot before that, with a plain screenshot and `shots.py single`.
   - After a sign-in through the app's own card, the app refuses code in that tab. Open the site in a new tab, where the user is still signed in, close the tab of the sign-in, and go on in the new one.
   - The site that holds the sign-in form can stay closed to code until the app restarts. When that is a separate login portal, take plain screenshots there and cover personal data in the file.
2. Paste the whole of `scripts/capture.js` into the browser's JavaScript tool once. It answers `cap ready` and keeps itself for that tab, so after a page change run `eval(sessionStorage.__cap)`.
3. Give it the pairs of real and safe text: `cap.setup({map: [['Somchai Jaidee', 'Requester'], ['test 002.pdf', 'Quotation - QT-2026-118.pdf']]})`. The helper applies them again before every tile, because React puts the real text back.

What to mask: real people's names become roles (Requester, Approver), test file names become believable business names, client names and logos become generic ones when the deliverable is generic, and ID numbers become valid-format test numbers.

- Input boxes and personal pictures (a photo, a customer's logo): `cap.show({'ID Card': '1234567890121', 'Email (Username)': 'requester@example.com', '.ant-modal-content img': 'blank'})` changes what the picture shows, by the label of the box or by a selector; `'blank'` is a plain grey picture, and the address of another picture works too. The form keeps its own values, and `cap.done()` puts them back.
- Canvas and PDF previews aren't touched, so use safe test documents there.
- `cap.leaks()` counts names, emails, ID numbers and phone numbers still visible, in the text and in boxes, without printing them.

To look round a site you don't know, use `cap.look()` (the text of the screen, without emails and long numbers) and `await cap.options('Status')` (every choice of a list) instead of reading screenshots.

## 3. Measure once per window size

The browser tools hand back pictures smaller than the screen, so a plain screenshot is good for finding things and too blurry for a document. The helper magnifies the page and shoots it in tiles; it only has to know how much the tool shrinks.

1. `cap.ruler()`, then a `screenshot`: its answer names the coordinate frame, for example 1211x908. `zoom` on exactly that, `[0, 0, 1211, 908]`; a zoom on part of the frame gives slightly wrong numbers.
2. `python3 scripts/shots.py scale` prints `{"kx": …, "ky": …, "fw": …, "fh": …}`, or says what was wrong with the zoom.
3. `cap.setup({kx: …, ky: …, fw: …, fh: …})`.

The pane has one size while it is closed and another once the user opens it, so let them open it and sign in first, and ask them to leave its size alone while you shoot. When the size changes all the same, `cap.plan` and `cap.tile` say so instead of giving a wrong picture: measure again and plan that picture again.

## 4. Shoot

Choose what the picture is taken from:

| You want | Run |
|---|---|
| A screen or full page of the site at 1440×1024, whatever the size of the pane | `await cap.open('/path')`; for the full page then `await cap.fit()` |
| A phone screen | `await cap.open('/path', {w: 375, h: 812})` |
| The page as it stands now, with a modal or menu open | `await cap.page()`; `await cap.page({full: true})` for the whole length |

`cap.open` shows the site in a frame on its own page, so the user is still signed in. If the site refuses to be framed, set the size with `resize_window` and use `cap.page()`. For a layout that exists only on phones, set the tab to the mobile size first and keep it there while shooting.

Then, for each picture:

1. Bring it to the state in the manifest. `cap.click('Submit')` and `cap.pick('Request Type', 'Memo')` work the usual Ant Design controls; on a site built with something else, click and choose with the browser tools and keep the rest of the steps.
2. `cap.plan()` for everything, or for one part: `cap.plan('.ant-modal-content', {pad: 12})`. Keep the JSON it returns.
3. Read the callout boxes now: `cap.box('button', 'Submit')` gives image pixels for the `callouts` column, lettered in the order the caption explains them; add `click=` and the letter when the step is a click.
4. When the row has a caption, `cap.says('Click **"Approve"** …')` returns the names in it that this screen doesn't show. Correct the caption in the manifest, or the step when the screen works differently.
5. For every row and column of the plan: `await cap.tile(r, c)`, then `zoom` on exactly the region it returned, at scale 1. Put the pairs in `browser_batch`; two to four zooms per batch keep the files as PNG.
6. `python3 scripts/shots.py stitch 03-1-create-full 'PLAN'` finds the tiles, checks that none is missing and saves `images/03-1-create-full.png` at 2x. A missing tile is named, so shoot that one again.
7. `cap.done()` before the next picture. `cap.clear()` at the end of the job removes the helper and the list of real names from the tab.

Things to know:

- Text and icons come out sharp. Photos, logos, PDF previews and canvas are only enlarged, since the page holds no more detail.
- A window with a password, PIN or OTP box comes out sharp while the box is empty and the pane is open, so shoot it before the BA types the code. With a code in the box, or with the pane closed or set to another size, the browser covers it and the whole picture can come back grey. Leave the box as it is: use the Playwright script, a plain screenshot at the pane's own size (`shots.py single NAME`, less sharp), or ask the user for one.
- A window longer than the screen (a profile form) scrolls inside itself: set `scrollTop` of its `.ant-modal-wrap` before `cap.plan`, so the button in the caption is in the picture.
- Don't scroll, resize or reload between `cap.plan` and `cap.done`. If the page changed, plan again.
- A site that follows the computer's dark mode comes out dark. For a light picture, call `resize_window` with `colorScheme: "light"` before shooting.
- With Playwright none of this is needed: `s.shot('03-1-create-full', full=True)` gives the 2x file, `s.box('…')` the callout box, `s.show = {…}` works like `cap.show`, `s.says('…')` gives the names in a caption that the screen doesn't show.

## 5. Check before handing over

- `python3 scripts/shots.py check manifest.xlsx`: every row has its file or a reason, every file has a row, callouts lie inside the picture, letters and captions match, sources are filled in.
- `python3 scripts/shots.py sheet images` makes a contact sheet. Look at every picture: no real names, client names, real emails or IDs; no half-loaded page, open tooltip or cut-off modal; dates and amounts that make sense; button and menu names word for word as on the screen.
- Keep the raw images clean, with no boxes or arrows burned in. `shots.py mark` draws numbered circles on a copy when a BRD figure needs them.

Report how many images were captured, and which rows are still open and why (needs data, needs a sign-in, not built yet). The browser pane stays signed in after the job, so ask the user to log out there. Where sign-in goes through a separate login page or portal, that is a second place to log out: it often stays signed in when the site itself logs out or times out. Open that page for them when you finish.

## Handing over

- **User manual**: `manifest.xlsx` and `images/` go to `ba-user-manual`, which places the pictures and draws callouts A, B, C and D from the boxes.
- **BRD screen table**: crop from the boxes with 16 px around each (8 CSS px at 2x): `python3 scripts/shots.py crop IMAGE x0,y0,x1,y1 OUT`, with `--pad 6` where controls stand close together. `shots.py join` puts two screens side by side for one figure. Marked, joined and cropped copies go into folders of their own, not into `images/`. `ba-brd-authoring` places them in Word. For a BRD picture that somebody handed over (a design, an old capture), `shots.py mask` covers names, emails and photos; pictures for manuals and test evidence are always shot from the real system.
- **Test evidence**: name the files by case ID and hand them to `ba-browser-test`, which writes results and images into the workbook.
