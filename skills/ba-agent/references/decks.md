# Decks and handover

Three deck templates sit in this skill's `assets/`. They share one neutral look (IBM Plex Sans Thai, one accent colour, a `[Logo]` box), and the speaker notes on each slide say in Thai what goes there, when to use the slide and when to delete it.

| Work | Template | Slides |
|---|---|---|
| Kickoff | `assets/Kickoff_Template.pptx` | 37, six sections and a support appendix |
| Requirement gathering | `assets/Requirement_Gathering_Template.pptx` | 26, one file per session |
| Journey and UI | `assets/User_Journey_UI_Template.pptx` | 9 layouts to duplicate |

## The team's own look, once

The templates carry no company. `scripts/brand.py` puts the team's name, logo and colour into copies, and later jobs start from those:

```bash
python3 scripts/brand.py assets/Kickoff_Template.pptx _templates/Kickoff_Template.pptx --company "XYZ Company" --logo logo.png --color 0F766E
```

- `--company` fills `{{Company}}` in slides, footers and notes. `--logo` fills every `[Logo]` box: they sit on the slide layouts, so new slides get the logo too. `--color` changes the accent colour of the theme, and with it every slide.
- It works on the Word and PowerPoint templates of the other BA skills as well. In the user guides the `[Logo]` boxes are the customer's, so there it changes the colour and leaves them for `slides.py`. A team that already has decks of its own uses those instead: copy one into `_templates/` and take its slides as the layouts.
- Without a logo or a name yet, leave the boxes and say so at hand-over: a deck with `[Logo]` in it isn't ready for the customer.

## Working with any of them

1. Load the `pptx` skill, copy the template to the project folder as `[Project]_[Kickoff|Requirement_S1|Journey_UI]_v1.0.pptx`, and read the speaker notes before filling anything.
2. Pick the slides that fit the scope and delete the rest, including their line in the agenda. Duplicate the repeatable ones (feature, question cards, month plan). Do this before editing text.
3. Replace every `{{...}}` from a source. What nobody has answered becomes `[TBC]` on the slide and a row in `open-questions.md`.
4. Cover: the project name grows upwards and holds about three lines. The customer band holds one line of about 26 characters, so use the short name ("ABC"), or make the text smaller for a longer one.
5. Keep the layout, fonts and colours, and the text run you type into: the font comes from the theme (IBM Plex Sans Thai, for Thai and English). Text without `{{...}}` is starting wording for any IT project, not a promise by the team: read it with the BA the first time, then change it only when the BA says so.
6. Screens come from the real system on DEV/UAT (`ba-screen-capture`). When this customer has no site of its own yet, ask the BA for the team's demo or shared DEV site, capture the standard flow there once the BA has signed in, and write under the picture which system it is and when it was taken, so nobody takes it for the customer's own. A picture of something that doesn't exist yet carries the label "Proposed UI" on the slide.
7. Validate, then `python3 scripts/fonts.py FILE`, render to images and look at every slide, pictures included.
8. Customer's copy: `python3 scripts/customer_copy.py DECK.pptx OUT.pptx` makes a separate file without hidden slides (it names them: pass that on to the BA), speaker notes, comments and the small cover picture that file lists show. A deck copied from an older one still has that customer's cover there. Then `python3 scripts/check_copy.py OUT.pptx --words "…"`, with the names of other customers, lists leftover `{{fields}}` and names.

## Kickoff

- Made from: the feature list with its man-days, the customer's day-one requirements, the presale deck, and what was said in the presale sessions (a transcript or the BA's notes), which explains the custom features. Ask for the feature list when it isn't in the folder: it decides the scope and the CR lines. Names, dates and the plan come from the BA or the PM.
- Read the customer's day-one requirements next to the product's spec or KB, and map each item to Standard, Configuration, Customization (CR) or Not in scope, with its reference in the proposal. A system built from scratch has no Standard: use In scope, Later phase or Not in scope.
- Scope and CR codes follow the team's feature list with its man-days, word for word, and the presale deck. The quotation and the contract aren't needed. The plan, the warranty and the service levels in the template are examples in `{{...}}`, never promises: take the team's real numbers from the PM or sales, and list them for the BA to confirm.
- Man-days: when the deck needs them, estimate per item with the assumption written next to each number, and mark them as a proposal for the BA to review.
- List what is out of scope and what could become a change request. Every unanswered point goes to "Open Questions for Kick-off" with an owner.
- After the meeting: the agreed actions go into the MOM, the questions into `open-questions.md`.

## Requirement gathering

- Made from: the kickoff deck for the scope (without one, the feature list or the minutes), the minutes or a transcript of the kickoff and of earlier sessions for what is still open, the customer's own forms and field lists when there are forms, and the spec or KB for what the product already does.
- One file per session. Session 1 has no "previous session" row; from session 2 carry over only the open points that belong to this session.
- Choose slides by scope: the form inventory only when there are forms, integration and migration only when they are in scope or need clearing up.
- Question cards: one question per card, an ID that stays the same in the decision log, the open points and the MOM, at most four cards per slide. Start with open questions. An option we propose is labelled as our proposal.
- Fit-gap keeps three answers apart: can the product do it, is it in scope, has the customer approved it.
- The meeting itself is minuted with `ba-mom`. An answer given in the room is "answered" until the person with authority confirms it.

## Journey and UI

- Made from: the requirement deck, the minutes or a transcript of those sessions for the answers, and a screen for each step. Without any of these, lay out the standard flow from the spec or KB, or the flow the BA describes, and mark every step "To confirm".
- Use it to have the customer confirm the flow and the screens before the BRD. It isn't an approval document.
- Flow first, then one slide per screen that needs confirming: which system, which role, what they do, what to confirm. Reuse captures that are still right, and shoot only what is missing.
- Labels: "Confirmed" only with evidence that the customer said so; everything else is "To confirm". Something the screens can't do yet goes on "Proposed Change / Open Point" and keeps its PROPOSED · NOT LIVE mark.
- Feedback goes through the MOM into the BRD and the open questions.

## Presale

There is no presale deck in this plugin: what it says depends on the team's own services. Ask the BA for the team's current file, copy it, and edit the copy. Without one, hand over an outline with the content per slide and say that no deck was made. Prices, dates and commitments come from sales, never from an older deck.

## Handover

Build the list from the deliverables in the kickoff deck and what the MOMs added later, not from what happens to be in the folder:

| # | Deliverable | File and version | Approved by, date, evidence | Language | Open items | Status |
|---|---|---|---|---|---|---|

- The latest file isn't always the approved one: find the approval (sign-off page, email, MOM) for that exact version.
- Status is one of Draft, Ready for review, Ready to deliver, Delivered, Accepted. "Delivered" and "Accepted" need evidence.
- Include training and KT: who was trained, when, with which manual, and what is still planned.
- Run `python3 scripts/check_copy.py FILE …` over every Word, PowerPoint and Excel file before it goes out: other customers' data, comments, tracked changes, speaker notes, hidden slides and sheets.
- Prepare the package and the cover email; the BA sends them. Keep raw test folders, scripts and internal notes out of the package.
