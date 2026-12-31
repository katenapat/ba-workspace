---
name: feature-spec-compiler
description: Consolidate scattered documents about a single feature (BRD excerpts, meeting notes, screens, Figma, design system specs, chat threads, tickets) into one unified feature spec, or work out what has to change in a spec that already exists. Use this whenever the user wants to "รวมเอกสาร", "รวม spec", "compile a spec", "merge docs into a spec", "ทำ spec ของ feature", "เช็ค spec กับ BRD", or has multiple sources about one feature and needs a single source-of-truth document. Trigger even when the user only says "ทำ spec feature นี้หน่อย" and points at a few files or links. Built for enterprise back-office work and supports bilingual TH/EN output. NOT for writing a brand-new PRD from a single vague idea - use write-spec for that; this skill is for AGGREGATING existing material.
---

# Feature Spec Compiler

Take the documents that already exist about one feature and turn them into a single, consistently structured spec. The job is **aggregation and reconciliation**, not invention: pull every relevant detail from the sources, deduplicate, resolve conflicts, and flag gaps. Never fill in a requirement that no source supports.

Reply in Thai unless the user writes in English. Read `references/house-rules.md` once per session if no other BA skill has loaded it yet.

**On a product that already has specs, read `references/existing-product.md` first.** Most of its features have a page already, so the usual result is a pointer to it or a small change, not a new document. The workflow below is for everything else, and for features that turn out to need a new spec.

## When to use vs. write-spec

- **This skill**: the user already has material (BRD sections, minutes, screens, Figma frames, component lists, chat threads, Jira tickets) scattered across places and wants one merged spec.
- **write-spec** (if installed): the user has only an idea or problem statement and wants a fresh PRD. Without it, say so and offer the parts the sources support.

An idea plus existing documents still belongs here: treat the idea as one more source.

## Workflow

### 1. Identify the feature and gather sources

One spec = one feature. Collect files (.docx, .xlsx, .pdf, .md), Figma links (frames, component bindings, screen codes), Jira and Notion pages, and pasted text (minutes, chats, lists). Read what is there and start; ask about missing sources together with the first draft, unless the feature itself is unclear.

- **A BRD alone isn't enough for a spec.** It stays at requirement level. Open what it points to as well: the screens (DEV captures, Figma), the field list or the form in use today, and the Jira tickets of the feature with their comments (read only). Compare field by field: a required attachment, a row limit or a button that the BRD never mentions shows up only there.
- **The source covers several features** (a BRD usually does): first make a split table, each requirement ID → page → kind of work → ready to write or waiting for which question, and count that every ID landed somewhere. Then write one feature in full, the one with the fewest open questions unless the BA picked another, and stop for the BA to read it.
- **The sources only name the feature** (a requirement whose who, when and how are all open): don't write a page of `[TBC]`. Hand over the questions instead, as a table the customer can fill in, and say where you looked.

### 2. Extract from each source

Record where every fragment came from (file and section, ticket ID, Figma frame and screen code, meeting date). Sort into: problem and business reason · requirements · flows and states · UI components and design-system bindings · acceptance criteria · constraints (legal, technical, timeline) · open questions.

### 3. Reconcile

- **Duplicates**: merge into one statement, list all supporting sources.
- **Conflicts**: ask what each source can answer (see house rules), then who had the authority, then which is newer. Note the conflict and the version that lost. If that doesn't settle it, it stays open. Never drop a conflict silently.
- **Gaps**: anything a complete spec needs but no source covers goes to Open Questions with an owner. A question that the BRD already numbered keeps that number, with the BRD version noted in `sources.md`: another version may number its questions differently.
- **Already answered**: a question that is open in the BRD but settled in Jira or in later minutes isn't open. Write the answer, and list it for the BA so the BRD gets updated too.

### 4. Compile the spec

Fill `assets/spec-template.md`: Overview · Problem and goals · User stories and flows · Functional requirements (P0/P1/P2, each with acceptance criteria) · Non-functional requirements · UI and design system (screen by screen: component, token, states) · Constraints and compliance · Open questions · Source traceability. Leave out a section that has nothing in it.

### 5. Deliver

- Default: Markdown in the project's `05_spec/`, one file per feature. A .docx (with the `docx` skill) or a Notion page when the user asks for it.
- Thai first with English side by side when sources are Thai, unless the user wants one language.
- Before handing over: every link opens, every diagram renders, no names or emails from the screens, and each rule and action has a line in `sources.md` that says where it came from.
- Say in one or two sentences what was merged, then list the conflicts and the open questions. Offer to turn gaps into tickets with `ba-jira-ticket`.

## Principles

- Every requirement that isn't obvious cites a source.
- The older version is recorded, not erased.
- A gap is an open question, never a guessed requirement.
- Describe screens in words: developers read the spec without the pictures.

When the team has a design system, take component and token names from it (a Figma library, a skill or a page the BA names) instead of describing colours and sizes.
