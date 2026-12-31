---
name: ba-mom
description: Turn a meeting's transcript or notes, checked against the slides that were shown, into a formal MOM in a fixed Word format with decisions, follow items and next steps, compare several summaries of the same meeting, and track matters to follow across PMO meetings. Use for ทำ MOM, สรุปประชุม, บันทึกการประชุม, MOM PMO, เทียบ MOM, ดึง transcript ประชุม, ไฟล์เสียงประชุม, follow item, or whenever a meeting needs to become decisions, actions and open questions.
---

# BA meeting minutes

A MOM records what the meeting decided, who does what by when, and what is still open. The BRD, Jira tickets and test cases are built from it later, so it says only what the meeting said, in a form that someone who wasn't there can act on.

Reply in Thai unless the user writes in English. Read `references/house-rules.md` once per session if no other BA skill has loaded it yet.

## Inputs

| | What to use |
|---|---|
| What was said | A transcript (`.docx`, `.vtt`, `.txt`) from Teams or any other tool, or the BA's own notes |
| What was shown | The slides used in the meeting, PPTX or PDF |
| The series so far | The last MOM in Word, for its format and its follow items. A Word file the BA already named for this meeting is usually a copy of it with the old content still inside: read that content as the last MOM |

Check first which of these came with the request. What wasn't attached may sit in a connected folder of the project, and a transcript in a recording or meeting app the BA has connected: look there by name before asking. If nothing tells what was said, ask once for all that is missing, in words like these:

> ประชุมนี้มี file เสียงหรือ transcript ไหม ถ้ามีแนบมาได้เลย พร้อม slide PMO ที่ใช้จริงและ MOM ครั้งก่อน ถ้าไม่ได้อัดเสียงไว้ พิมพ์สั้นๆ ว่าตกลงอะไรกันบ้างก็ได้

- **Only an audio or video file:** Claude can't listen to it, and in a chat the speech-to-text models usually can't be downloaded, so don't spend time trying. Say so in one line and give the two quick ways to get the text, both of which know Thai: in Teams, open the meeting, then Recap, Transcript, Download (the organizer and co-organizers can); or in Word on the web or on Windows, Home > Dictate > Transcribe > Upload audio (`.mp3`, `.m4a`, `.mp4`, `.wav`), with Thai chosen as the language, and with speakers and times if it offers them. In Claude Code on the BA's computer, a speech-to-text program already installed there will do. Never send a customer's recording to an outside transcription site.
- **Nothing recorded:** work from the BA's notes and the slides. Slides show the date, the numbers, the status and the plan, never what was agreed: a topic whose outcome nobody gave gets `[TBC ผลการหารือ]`.
- **No slides:** a figure or a date that was only heard goes on the BA's list to confirm.
- **Several recordings on the same day:** confirm which one.
- **Date, time and people:** a recording carries the date it was saved or uploaded, often a day later, so take the meeting date from the slide cover, the calendar or what was said. Real names in a transcript show who spoke; who only listened is still a question. A missing place, attendee list, time or number doesn't hold up the draft: leave it `[TBC]` and ask at the end. Never carry the attendees or the time over from the last MOM; show last time's list with the question, so the BA only strikes out who was absent.

## Steps

1. **Fix names first.** Transcripts mishear proper nouns, such as the system, customer and product names. Correct them in the first pass and keep the list in `sources.md`, so the next meeting starts with it. A name you can't confirm goes on the BA's list.
2. **Sort before writing.** Put every point into one of three piles, and show the doubtful ones together with the draft:
   - **Decision**: someone with authority said yes, and nobody objected afterwards.
   - **Discussion**: opinions, proposals and ideas still open. Rejected ideas are written as not taken up, with the reason, so nobody re-opens them by accident.
   - **Open question**: asked but not answered, or taken away by someone (note who).

   The business decides requirements and developers decide how to build them. A developer's remark about a business rule stays discussion until the business accepts it, and silence is not agreement.
3. **Numbers and statuses follow the slides**, not the transcript. When the two disagree, write the slide's figure and raise the difference. When two slides disagree (a dashboard dated last Friday still says In progress, the status page says Done), write the one that matches what was said in the meeting, and raise it.
4. **Walk the previous follow items row by row**: `python3 scripts/mom.py read LAST_MOM.docx` lists them. Each one ends up closed, in progress with a new date, or dropped with the reason. Don't conclude "all closed" from the transcript. An item keeps its wording and its number; a new one takes the next unused number. An item closed today stays in this MOM and leaves the next one. An item with an open part, such as an approval still to come, isn't closed, even when the summary already covers it. Then read the slides' own follow list: a row still open there that nobody raised goes on the BA's list, not into the MOM.
5. **Write in the series' format** (below). Keep the facts that change what someone does next, such as data already received or the reason an option was ruled out.
6. **Check** that every decision traces back to the recording or a slide, every follow item has the owner and date that were said, and nothing appears that wasn't said.
7. **Deliver** the Word file. Say first where the content came from, one short line per source with the file's name and what was taken from it: the transcript or the BA's notes (what was discussed and agreed), the slides (date, figures, statuses, plan) and the last MOM (layout, old follow items). Then a short list for the BA: doubtful points, names to confirm, what changed against the last MOM (`mom.py compare`). Add the decisions to `sources.md` and the open questions to `open-questions.md`, then offer the next step: tickets with `ba-jira-ticket`, or changes to the BRD.

Three marks, each with its own meaning:

| Mark | Use |
|---|---|
| `—` | Nobody in the meeting named an owner or a date. True as it stands, so it may go out |
| `[TBC]` | The BA has to find it out before the MOM goes out, such as the place |
| `[ฟังไม่ชัด 12:30]` | The recording can't be made out. Keep the point where it belongs, with the minute, and ask |

A MOM with `[TBC]` or `[ฟังไม่ชัด]` in it is a draft, not ready to send. Say so when handing it over.

## The format

Start from the Word file the BA gave for this meeting, or the previous MOM of the same series, then the team's own MOM template, or `assets/MOM_Template.docx` when there is none of these. The finished file keeps the name the BA gave. If the BA gave none, follow the pattern of the last MOM's name, or `MOM_[Project]_[Meeting]_[YYYYMMDD]_v1.0.docx` in a new series, always with the date of the meeting. `fill` never writes over the file it starts from: save the result in another folder under that name, and ask before replacing a file in the BA's own folder.

The blank template carries no brand: its header and footer say `[Company]`, which `"company"` in the JSON fills in. `scripts/brand.py` of the `ba-agent` skill writes the name and the team's colour into a copy for `_templates/` once, and every later MOM starts from that one.

A MOM has four parts and keeps them:

| Part | What goes in |
|---|---|
| Meeting details | Project, topic, type, date and time, place, who prepared it, distribution, attendees by team |
| Meeting Summary | One numbered topic per subject, then what was discussed and decided |
| Follow Item Summary | Six columns: ลำดับ, หัวข้อ, รายละเอียด, ตอบคำถาม / ขอข้อมูลเพิ่มเติม, สถานะ, ผู้รับผิดชอบ |
| Next Steps | What has to happen before the next meeting, soonest first, with owner and date. About as many as the series has; the rest is already in Follow Item Summary |

- Formal Thai, teams and roles instead of individual names unless the series uses names.
- Status is `In progress`, `Pending confirmation` (waiting for the other side's answer), `Closed` or `Dropped`. A series that already uses other words, such as `Open` and `Done` in its MOMs or slides, keeps them. `fill` gives each status the colour it had in the older file.
- Due dates go into รายละเอียด or ตอบคำถาม, not into a new column. Don't add a References section; sources stay in the project folder.
- Keep fonts, widths, header and footer. Follow Item Summary or Next Steps may be left out only when the meeting had none.

Write the content as JSON (the shape is at the top of `scripts/mom.py`, and `read` prints it for any MOM), then:

```bash
python3 scripts/mom.py fill LAST_MOM.docx content.json MOM_ABC_PMO5_20261222_v1.0.docx   # or assets/MOM_Template.docx as the base
python3 scripts/mom.py compare LAST_MOM.docx MOM_ABC_PMO5_20261222_v1.0.docx             # closed, moved, new, gone
python3 scripts/mom.py check MOM_ABC_PMO5_20261222_v1.0.docx                             # open marks, numbers, statuses
python3 scripts/check_copy.py MOM_ABC_PMO5_20261222_v1.0.docx                            # personal data, comments, leftovers
```

`fill` clears everything old first, keeps the look, and names each meeting detail it left as it was in the older file. Then render the file (`scripts/fonts.py FILE` gets the font it needs, the `docx` skill has the converter) and look at every page.

## Comparing several summaries of one meeting

When one meeting has an AI summary, an official MOM and a backlog sheet, or notes from several people:

1. List what matches and what each version is missing.
2. Summarise only the missing points.
3. Merge them and look for gaps, using only what the documents say. Don't measure them against what good minutes ought to contain.
4. Use the most detailed version as the base.

## Rules

- Only what was said. If the meeting didn't mention the current behaviour, leave it out and ask, rather than filling in what everyone in the room supposedly knew.
- A later meeting replaces an earlier decision when the people who decided had the authority to. Keep the old one with its date in a superseded list.
- Remarks that anyone in the meeting, or the BA, marks as off the record stay out of the MOM, the project files and every later document. Tell the BA at which minute it was said, never what was said.
