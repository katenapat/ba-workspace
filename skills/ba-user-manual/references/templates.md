# Manual templates and how to fill them

## Which template

The customer's latest guide comes first, then the team's own templates (`_templates/`). With none, take the blank one from `assets/`:

| For | PowerPoint, EN | Word, TH |
|---|---|---|
| People who send requests | `User_Guide_Template.pptx` (40 slides, 50 pictures) | `UserManual_Requester_Template_TH.docx` |
| People who approve them | the same file: chapter 3 is for requesters, chapter 4 for approvers | `UserManual_Approver_Template_TH.docx` |
| Admin, Back Office | `Admin_Guide_Template.pptx` (40 slides, 43 pictures) | `UserManual_Admin_Template_TH.docx` |
| Staff who create documents from another system's data | | `UserManual_Integration_Creator_Template_TH.docx` |
| People who receive such a document | | `UserManual_Integration_Recipient_Template_TH.docx` |

PowerPoint suits people who follow steps on pictures. Word suits forms that need every field explained, with a table for each screen. A project with both gets one file per role and format, not one mixed book. A per-form manual (only field tables) uses chapter 5 of the Requester template.

The templates carry no brand. A team that makes manuals often puts its look in once: `scripts/brand.py` of the `ba-agent` skill writes a copy with the team's name, logo and colour for `_templates/`.

They describe a made-up system in which people send requests and others approve them. Delete what this system doesn't have, check the rest on the real screen, and add what is missing. For the PowerPoint guides, "What this system has" below says how. For another kind of system (a shop, a booking, a report) keep the frame, the introduction, the log-in and account chapters, and write the chapters in between new.

## PPTX: `scripts/slides.py`

The two PowerPoint templates are complete guides: cover, contents, dividers, titles, steps, arrows, lettered lines and dashed frames are all there. To be filled in:

- `[Customer]`, `[System Name]`, `[Web portal URL]`, `[Back office URL]`, `[Support email]` and the `[Logo]` boxes, which are for the customer's logo: `d.customer(…)` does it. Everything else in brackets, such as `[7]` days or the working hours, gets its value in the shot list or in the sheet of texts.
- Every screen is a grey drawing. The number in its lower left corner (`3.5-02`: section 3.5, second picture) is its key in the shot list. A drawing never goes to a customer.

A finished guide looks like its template on every slide. Change pictures, callouts, captions and the customer's details; leave layout, sizes, fonts and colours alone.

1. `python3 scripts/slides.py shots TEMPLATE 07_manual/manifest.xlsx --drop 2.2A,4.6` writes the shot list: one row per picture in reading order, with the callouts and captions the template has. `slides.py list FILE` shows slides, sections and picture numbers.
2. Capture the rows with `ba-screen-capture`: the same moment on the real system, in a window of 1440×1024. Put the file name in `image`, the places of its elements in `callouts`, and the real names and steps in the caption. A row without a new caption keeps the template's.
3. The build script sits next to the manifest (`07_manual/build_user_en.py`) and runs from the project folder:

```python
import sys
S = "<this skill's folder>"; sys.path.insert(0, S + '/scripts')
from slides import Deck, manifest

rows = manifest('07_manual/manifest.xlsx')                     # pictures in 07_manual/images/
d = Deck(S + '/assets/User_Guide_Template.pptx')               # or the team's copy in _templates/
print(d.texts('07_manual/texts.xlsx'))                         # the texts outside the shot list
d.drop('2.2A', '4.6')                                          # what this system doesn't have; the rest is renumbered
d.customer('ABC', system='ABC Request', portal='https://portal.example.com', support='help@example.com', logo='07_manual/logo.png')
print(d.fill([r for r in rows if r.get('slot')]))              # pictures by number, callouts and captions where a row differs
d.new_section('3.9 Recall a Request', [r for r in rows if r['page'] == '3.9'], after='3.8')
print(d.contents())                                            # contents page and page numbers
d.save('07_manual/User_Guide_ABC_EN_D1.0.pptx', final=True)    # without hidden slides and speaker notes
```

- `drop` and `--drop` take a chapter (`4`), a section (`2.2A`, or its title) or one slide, by the number of a picture on it (`3.5-03`). What comes after closes up: chapters, sections, step letters and references such as "see 3.6". A reference to something you dropped stays in brackets (`[3.6]`) and `check` names it: rewrite that sentence.
- In the shot list and the sheet of texts, section and picture numbers are always the template's, also after a `drop`, so both sheets keep working. The title and `after` of a new section have the numbers of the finished guide.
- Read what `fill` and `contents` print: the pictures still missing and who has to give them, letters and caption parts that don't match, and texts that run past the foot of a slide.
- The parts of a caption column stand in letter order: the first part belongs to the first letter of `callouts`, and a text without a letter (a remark) comes last. A row with new places for its letters keeps its captions; one letter more or less needs one part more or less.
- A line break in a caption cell is a new line on the slide. Some captions are a heading with a list: keep one line for each line of the template.
- A text that gets longer pushes down what stands below it. When the last one then runs past the foot of the slide, `fill` or `save` names the slide: shorten the text. `check` finds texts that run into each other.
- `portal` and `back_office` are the address without `/login`. A guide for no one in particular: `d.customer('…', logo=None)` with the product's name.
- Callouts, in pixels of the picture: `A=x,y` a point, `A=x0,y0,x1,y1` an element. The tool draws the dot, the line and the letter beside the picture, a dashed frame when the element is large (`frame=B` always, `plain=C` never), the letter on the left with `left=D`, and the hand with `click=A`. `box=x0,y0,x1,y1` is a dashed frame without a letter. `capture.js` and `ba_browser.py` give the boxes in the same pixels.
- New sections put two pictures on a slide; a row with `step` = `wide` gets a slide of its own with its captions beside it.
- One chapter for now: `d.keep('4')`. The cover, the contents and the contact page stay, and so do the chapter numbers.
- Text outside the shot list: `slides.py texts TEMPLATE 07_manual/texts.xlsx --drop 2.2A,4.6` lists every title, note and remark once, with its slides in the template. Fill in the last column only where a text changes; `-` takes it out, in this sheet and as a part of a caption. A `-` on one text of a card (1.2) or a status (1.3) takes out the whole card or row. `d.texts(…)` comes right after `Deck(…)`, before `drop` and `customer`.
- The seven statuses in 1.3 are examples: write the system's own names there, what they mean and what the reader does next. For more statuses than rows, copy a row in PowerPoint.
- For the Thai book fill in every row of both sheets, add `d.replace('Table of Contents', 'สารบัญ')`, and use `lang='th'` in `fill` and `new_section`.
- **Next version**: `Deck` opens the last guide in the same way. Take the shot list and the texts from that file, not from the template, and re-shoot only what changed.
- `slides.py check FILE` lists drawings that are left, everything in brackets, contents that don't match and letters without a caption. Validate with the `pptx` skill and look at every slide.

### What this system has

The template's text is true for the made-up system only. Find out what this one has, from the BRD, the KB or the live site first and from the BA for the rest, in one round:

| Does the system have | Where the site shows it | Without it, drop | Then look for |
|---|---|---|---|
| Log-in with a company account (Microsoft, Google, the company's own) | Log In page: a button for it | User 2.2A; Admin 2.1A | company account |
| Log-in with email and password | Log In page: Email, Password | User 2.1, 2.2, 2.3, 6.2; Admin 2.1 | password, register |
| A code by email or an app after the password | the window after **Log In**: the BA, who signs in, sees whether it comes | nothing: with it, one more section after 2.2 | code |
| Drafts | the form: Save Draft | User 3.6 and the status Draft | draft |
| Returning a request for changes | an open request, signed in as its approver: Return | User 3.7, 4.3 and the status Returned | return, resubmit |
| Cancelling by the requester | More menu of an open request | User 3.8 and the status Cancelled | cancel |
| Approving several requests together | Inbox: a tick box before each request | User 4.5 | several, selected |
| A substitute for an absent approver | the menu under the user's name | User 4.6 | substitute |
| A PDF of the request, lists as Excel | More > Download PDF; Export above a list | User 5.3; Admin 8.2 | export, download |
| Due dates | the form: Due Date | the status Expired, letter C of 3.2 | due date, expire |
| People who only read | the roles in the Back Office, or ask | the card Viewer in 1.2 | viewer |
| More than one language | the settings, or a switch at the top | letter A of 6.3 | language |
| Each menu of the Back Office | the Back Office menu | its chapter or section in the Admin guide | the menu's name |
| Import from Excel, invitations | Users: Import, Invite | Admin 3.3, 3.4 | import, invit |
| Permission groups next to roles | the menu | Admin 4.2 | permission group |
| Forms the admin builds | Forms: a form opens with its fields | Admin 6.1 | publish |
| Routes that depend on the amount | Approval Routes: the kind of route | Admin 6.2A | amount |

`cap.look()` reads a screen without personal data, `await cap.options('Status')` every choice of a list; file types and sizes stand beside the upload button. Then four passes over the text:

1. **What is left of a dropped feature.** `d.mentions('substitute', 'draft')` after `drop`, or `slides.py mentions FILE "substitute,draft"`, lists the sentences that still speak of it, each with its place: a picture and letter (that row of the shot list) or `texts` (the sheet of texts). A running head stands once in the sheet and changes on all its slides.
2. **Names on the screen.** For every picture, `cap.says(caption)` in the browser pane or `s.says(caption)` in the script returns the names in quotes or bold that the screen doesn't show, word for word and with the same capitals. Correct the caption; when the screen works in another way, the step.
3. **Limits.** `slides.py mentions FILE --numbers` lists the sentences with times, tries, sizes and file types. Most can't be seen on a screen: compare each with the BRD or the KB. What no source confirms goes on the BA's list, with what the guide says for now.
4. **What the template doesn't have.** `d.new_section()` from the approved rules and the real screens, `[TBC]` where no source says how it works.

## Word: `scripts/book.py`

```python
import sys
S = "<this skill's folder>"; sys.path.insert(0, S + '/scripts')
from book import Book
b = Book(S + '/assets/UserManual_Requester_Template_TH.docx')
for box, value in (('[Customer Name]', '…'), ('[Project Name]', '…'), ('[System Name]', '…'), ('[Version]', 'D1.0')):
    b.replace(box, value)                                 # book.py outline shows the headings and tables first
b.logo('07_manual/logo.png')                              # the customer's; the team's own: who='company'
h = b.find_heading('การสร้างคำขอ')
t = b.next_table(h)                                       # grey picture box: a one-cell table
b.set_cell(t.find('.//{*}tc'), b.picture('07_manual/images/3-1-create-full.png', width_cm=16))
f = b.next_table(t)                                       # field table: No. | field | explanation | R/O/C/D
examples = f.findall('{*}tr')[1:]
f.append(b.row(examples[0], ['1', 'Subject', 'ชื่อเรื่องของคำขอ สูงสุด 100 ตัวอักษร', 'R']))
b.remove(*examples)                                       # the template's own rows go when the real ones are in
b.save('07_manual/UserManual_ABC_Requester_TH_D1.0.docx')
```

- The field table shows three headings over four columns: the first heading covers number and field.
- Keep the legend (R Required, O Option, C Condition, D Display) under the first field table.
- One section per screen, as chapter 5 shows. A chapter this system doesn't have goes out with its picture box and table: `b.remove(*b.section(b.find_heading('…')))`. The heading numbers in these books are typed, so correct the later ones with `b.replace` before you run `toc`.
- `python3 scripts/book.py toc FILE` rewrites the contents page, `book.py check FILE` finds places that disagree and lists what is still to fill in.
- For another customer's guide used as the base: `b.for_customer()`, then `check_copy.py FILE --words "…"` with that customer's names in Thai and English, then look at every picture.

## Looking at the result

`python3 scripts/fonts.py FILE` first: without the book's fonts (IBM Plex Sans Thai, TH Sarabun New) LibreOffice breaks lines and pages in other places. The PDF that goes to the customer is best exported from PowerPoint or Word on the BA's computer; a PDF made here is for checking, unless `fonts.py` found every font.
