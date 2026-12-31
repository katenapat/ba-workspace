# A product that already has specs: point, change or write

For work on a product whose features are written down: usually one page per feature, in a repo or a wiki, with a KB that explains the product around them. A Draft page, or one without a review date, is usable as it stands.

## 1. Find what exists

Look for the feature in the spec pages, then in the KB. "Product knowledge" in `house-rules.md` says how to find and read both. Note the page, its revision and the date of the KB. If the original can't be opened, work from a copy and say so. Not finding a page is not proof that the feature is new.

## 2. Decide what the work is

| What the customer needs | What to deliver |
|---|---|
| **Standard**: the product does it already | The page and rule numbers. No new document |
| **Configuration**: a setting with agreed values | The values and what to test, in the project's own file |
| **Customization**: the product does it another way | Only the change: Add / Replace / Remove against the page, with the current text and the proposed text |
| **New**: checked, and no page covers it | A new page in the team's own format, see section 3. Without one, `assets/spec-template.md` |
| **Integration** | The interface that exists plus the confirmed missing details: fields, direction, trigger, errors, retry, access. Never a guessed API |

A project's fit-gap from kickoff or requirement gathering already answers this for most items: reuse it, and look again only at what changed or is unclear.

## 3. Write the page or the change

- A new page: read the team's rules for pages (a `CLAUDE.md`, `CONTRIBUTING.md` or style page in the same place) and one finished page of the same kind, because a blank template is often older than the pages in use.
- A feature with several steps on one screen is one parent page (scope, journey, workflow, shared rules) and one child page per step.
- The number of a new page is given by the owner. Until then write `[number]` in its place, never a made-up one.
- What was built for this customer only goes into this customer's page, and is listed once for the BA with the question whether every customer should have it.
- An error message the screens didn't show may be quoted from the product's translation files when the rule behind it has another source, with `[TBC]` until somebody has seen it on the screen: what the system shows can be worded differently. A message there without such a rule is a question, not a rule.

For a new page and a change alike:

- Keep the page's own headings, IDs, language and format, and touch nothing around the change. If the team's template can't be opened, deliver the change as notes and say that it isn't in the page format. New IDs are given by the owner.
- Text flow next to a horizontal Mermaid flowchart. Jira keys as links. A change request stays out of the page until it has a Jira task.
- On an existing wiki page, mark new or changed text (a colour, or the wiki's own suggestions), so a reviewer finds it.
- Content only in the page: no source tags, dates or traces of how it was tested. Sources stay in the project's `sources.md`. `[TBC]`, Figma screen codes and Jira keys do stay.
- Check the flow, fields, actions, permissions, validation, statuses, errors, notifications and acceptance criteria that the change touches, and list the test cases it affects.

## 4. Hand over

- A customer-only change stays in the customer's project. A change for the product is a proposal: the owner of the spec puts it in. Never commit, push, merge or edit the KB.
- Report: pages used as they are, what changes, conflicts and open questions with owners, and what is held back and why.
- When something built from a spec turns out wrong, find the cause first: wrong page or version, a misreading, a mistake in the page, or a defect in the system. Propose a correction to the page only for the third.
