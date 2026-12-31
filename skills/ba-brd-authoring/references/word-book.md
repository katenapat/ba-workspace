# The Word file: templates, building, checking

## Which base

Continue from this project's latest book when there is one, then from the team's or the customer's own template. Otherwise copy one of these from `assets/`, never another customer's book. The templates also help with a book that already exists: `book.py compare TEMPLATE BOOK` shows everything that belongs to a missing section (its screens, menu rows, statuses, FR).

| Template | For | Look and language | Chapters |
|---|---|---|---|
| `BRD_Web_System_Template_EN.docx` | A web system with a portal and a back office | Grey table heads, English | Introduction · System overview (with out of scope) · Features (journeys, back office, web portal, email) · Non-functional · Integration · Open items. The requirement table stands once, in 2.2.1: copy it into every feature section |
| `BRD_Approval_Workflow_Template_TH.docx` | Forms that approvers approve, return or reject | Navy table heads, Thai with English terms | บทนำ · ขอบเขตงาน · ข้อกำหนด (Requester, Approver, สถานะ, FR) · การเชื่อมต่อระบบ · ประเด็นรอยืนยัน |
| `BRD_System_Integration_Template_TH.docx` | Forms whose data comes from another system, or whose result goes back to one | Navy table heads, Thai with English terms | บทนำ · ขอบเขตงาน (พร้อมสถาปัตยกรรม As-Is, To-Be) · ข้อกำหนด (Requester, ผู้รับเอกสาร, สถานะ, FR) · แบบฟอร์ม · Master Data · การเชื่อมต่อระบบ · ประเด็นรอยืนยัน |

Another system plus approval in the new one, the usual pair: start from the integration template and bring the approval chapter in. The two have the same styles, so `take` copies it with its pictures:

```python
b, o = Book('assets/BRD_System_Integration_Template_TH.docx'), Book('assets/BRD_Approval_Workflow_Template_TH.docx')
part = b.take(o, o.section(o.find_heading('กระบวนการผู้อนุมัติ', 2)))
b.after(b.section(b.find_heading('กระบวนการผู้ขอ', 2))[-1], *part)                    # it becomes 3.2, the recipient's chapter 3.3
b.remove(*b.section(b.find_heading('สถานะของคำขอ (Request Status)', 3)))             # the approval chapter has the statuses
b.remove(*[p for p in part if p.tag.endswith('}p') and text(p).strip().startswith('ภาพที่ ')])   # this template has no figure numbers; text is in book.py too
```

Then number the FR rows on, point `หัวข้อ 3.1.2` and the recipient's `หัวข้อ 3.2` at their new places, take out the note in brackets that asked for this chapter, and run `check`.

Another language: translate the text in place and keep the structure.

A system none of them fits: copy the one whose look and language suit. Write the new chapters after the last old one first, because `heading`, `table` and `para` copy from what is in the book, and take the old chapters out only then.

What is inside a template:

- `[…]` is a value to fill in or a choice to confirm. In `[A / B / both]` keep the one this customer uses. A sentence or a table row that stands whole in brackets is for customers who use that part: take the brackets off, or take the line out. Figures such as `[7]` days are usual values: confirm each one.
- Text without brackets is what a system of this kind usually does. It is starting text, not a source: keep it only for features in scope, check each sentence against this project's sources (on an existing product, its spec or KB) and cite those. What no source knows is a question: mark it `[TBC-nn]`, never let it stand as a rule. Say at hand-over which sentences are still the template's own.
- A template holds the usual chapters, not every feature, and nothing that belongs to one customer: no name, system, value or feature built only for them. What a customer asks for goes into that customer's book.
- Sentences about laws and standards are for the BA who owns the book to review with legal: list them at hand-over.
- Grey pictures show which screen belongs there and at which size. A capture from DEV or UAT, a Figma frame or a mock-up fills one equally well. When nobody has a picture, take the box and its caption out, renumber, and let the paragraph and the table describe the screen. Their alt text starts with `PLACEHOLDER`; `set_picture` clears it. `b.placeholder('ภาพหน้าจอ: …', 7, 14)` makes a new one, so `check` keeps counting it.
- Many forms in one project: add a section with the list of forms (code, name, language, who may use it), and a table of permission groups when the rights differ. No template has them.

## Working with `scripts/book.py`

Everything new is copied from something already in the book, so fonts, numbering and borders stay. Look first, then write one script per version and keep it as `03_brd/build_D0.4.py`:

```bash
python3 scripts/book.py outline BRD_x_D0.3.docx            # headings, tables and figures in order
python3 scripts/book.py find BRD_x_D0.3.docx "Returned"    # every place a word appears, for the ripple
```

```python
import sys; sys.path.insert(0, "<this skill's folder>/scripts")
from book import Book
b = Book('BRD_x_D0.3.docx')

b.new_version('D0.4', '24 December 2026', 'BA Team', 'เพิ่มหัวข้อปฏิเสธคำขอ')   # cover + one row; older rows stay
b.set_text(b.find('ปัจจุบัน [ลูกค้า]'), 'ข้อความใหม่ทั้งย่อหน้า')
b.replace('[ลูกค้า]', 'ชื่อย่อลูกค้า')                          # everywhere, headers and footers included; within=p for one paragraph

h = b.find('หน้ารายละเอียดคำขอ', style='Heading4')         # a screen section
pic = next(e for e in b.section(h) if list(e.iter('{*}drawing')))
b.set_picture(pic, '03_brd/images/3-2-1-1-detail.png')    # keeps the width; smaller only when it wouldn't fit the page

t = b.next_table(h)                                       # its screen table: number | crop + name | explanation
like = t.findall('{*}tr')[1]
crop = b.picture('03_brd/crops/approve.png', width_cm=2.9, border=None)
t.append(b.row(like, ['6', [crop, 'Approve'], 'อนุมัติคำขอ ...']))

new = b.heading(4, 'หัวข้อใหม่')                            # a new section goes after the last element of the one before it
b.after(b.section(h)[-1], new, b.para(b.find('ย่อหน้าปกติ'), 'เนื้อหา **ตัวหนา** และ [TBC-07]'))
b.remove(*b.section(b.find('หัวข้อที่ตัดออก', style='Heading3')))

b.save('BRD_x_D0.4.docx')                                 # won't overwrite; writes the new file name into the header
```

Also there:

| Need | Call |
|---|---|
| A heading, not a sentence with the same words | `b.find_heading('Approve')`, with the level as second argument when the title appears twice |
| A chapter from another book with the same styles | `b.take(other, other.section(heading))`, then `b.after(…)`. It stops when the styles or lists differ |
| Customer's logo on the cover and in every header | `b.logo('03_brd/images/logo.png')` |
| The team's own logo and name, when the template is still the blank one | `b.logo('_templates/our_logo.png', who='company')`, then `b.replace('[Company]', 'XYZ Company')` |
| The small picture in a menu row | `b.set_crop(cell, '03_brd/crops/approve.png')`: as wide as the cell allows, never above screen size |
| A new table from an old one | `b.table(like, rows, head=1)`, then `b.widths(table, [1.6, 8.6, 2.6, 3.0])` in cm, or it keeps the column widths of the old one |
| An English-only book | `b.drop_column(table, 2)` takes the Thai column out |
| A line under a picture, for example "Proposed UI" | `b.caption('…')` |
| A new picture in a book that writes its captions above the pictures | `b.picture(file, 13, caption_below=False)` |

- `**bold**` and `[TBC-07]` (red) are understood in every text. A new line inside a cell starts a new paragraph. Where the first column numbers itself (most menu tables of the integration template, the email matrix of the web system template), pass `''` for that cell.
- Picture then caption (`ภาพที่ n: …`) then text then table. Renumber captions and references when a figure goes in or out.
- Pictures have three folders: `03_brd/images/` for the clean captures, `03_brd/figures/` for copies with red number circles or two screens side by side, `03_brd/crops/` for the small pictures in the tables. The commands are in `shots.py` of the `ba-screen-capture` skill: `mark`, `join` (left and right picture of one figure) and `crop`.
- Crops for a menu row: only the button or the field with its label, at most about 900 px wide in a 2x picture. Wider ones become unreadable in the cell.
- A flow or status picture: write it in Mermaid, then `mmdc -i flow.mmd -o flow.png -s 3 -w 1400 -b white` (npm package `@mermaid-js/mermaid-cli`), with the font of the book in the `init` line. At most four or five boxes in a row; a longer flow goes in two rows (`flowchart TB` with one `subgraph` per row, each `direction LR`). Text under about 8 pt on the page is too small.
- A Figma link: take the picture with the Figma connector (`get_screenshot` with `enableBase64Response: true` saves a file here). It gives at most the size of the frame, so shoot the whole frame and crop. A pop-up drawn beside its frame needs a shot of the section around both. `shots.py mask` covers a name, an email or a photo in a picture somebody handed over.
- Word stores Thai and English as separate pieces of text and underlines the whole line in red when they are mixed up. `Book` does this for every text it writes. If you ever write the XML yourself, put Thai in a run of its own with `<w:cs/>`, and English in a run without it.
- An `Edit` here and there works too, but keep all changes of one version in one script: when the BA sends back an edited file, compare it (`book.py compare OLD NEW`), take their file as the new base and run the rest again.

## A version

1. Copy the last version under the next number: `D0.x` while drafting, `D1.0` when it goes to the customer for review, `F1.0` when it is approved, unless the project counts another way.
2. Cover (version and date) and version table, with `b.new_version(…)`: one line that says what changed, in the BA's words.
3. `python3 scripts/book.py check FILE` finds versions that differ between cover, table and file name; IDs used twice or missing; `[TBC]` marks without a row; references to sections or figures that aren't there; headings with nothing under them. Grey pictures and brackets still to fill in are listed apart. `book.py compare OLD NEW` lists what changed and which sections got another number.
4. `python3 scripts/fonts.py FILE` once per workspace, so that a render has the book's own font; without it every page number is off. Then `python3 scripts/book.py toc FILE` writes the contents page with the real page numbers. Those numbers come from a render, and Word may count a line differently: before the book goes out, open it in Word once, right-click the contents page and choose Update Field.
5. Validate with the `docx` skill's `validate.py --original`, make the PDF (`book.py pdf`), and look at every page that changed: picture and caption together, no table row cut in half, no page that is empty or half empty (make the next picture a little smaller, or take out a leftover page break).

## The customer's copy

Make it from the working file, as its own file:

- `b.for_customer()` takes out comments, add-in panels and highlights. Accept or remove tracked changes first.
- Clear the source codes (`MOM-1222`, `DEV`, …) from the text, and take the Source column out of every requirement table (`b.drop_column(table, 4)`) or empty it. Clear the words that say how the book was made too: Figma, ระบบทดสอบ, แคป, สไลด์, file names, test accounts. "ผลบน DEV" in an open item becomes the plain question. A note such as "Proposed UI" under a picture stays: it is there for the customer.
- `python3 scripts/check_copy.py FILE --words "…"`, with the names of other customers and of people in Thai and English separated by commas, lists what is left. It reads text only, so look at every picture too.
- Send .docx and PDF. The working file with its codes stays in the project folder.
