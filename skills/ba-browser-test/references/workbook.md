# The test workbook

Use the project's own workbook when it has one. Otherwise start from the team's template, or `assets/Test_Script_Template.xlsx`. One **definition** file (the Master) holds the cases; every round (DEV, UAT round 1, UAT round 2) is a **run copy** of it. The customer gets a run copy, never the Master.

## Sheets

| Sheet | Holds |
|---|---|
| `00_Summary` | Totals, a row per test set, positive/negative, manual/automated, what each status means, and the round's details (Execution Information, at the bottom) |
| `00_Index` | Every case with its test set and title |
| `TS01_…`, `TD01_…` | The cases of one test set, and the data for each case |
| `Ref_Test_User` | Account aliases per role (Creator1, Approver1). Aliases only: real emails and passwords never go in |
| `Ref_Test_Document` | The documents or records the cases use: alias, file, creator, approvers in order, status to start from, what to prepare |
| `Ref_Document_Status`, `Ref_Feature_Fields`, `Ref_Integration_API` | What each status means, the fields on a screen, the interfaces to check. Take out what this set doesn't use |

Yellow cells change with the environment: look at them again before every round.

## Columns of a TS sheet

| Columns | Filled in by | What |
|---|---|---|
| A–I | the author | TS number, scenario, Positive/Negative, case ID, title, steps, test data, expected result, expected image |
| J–R | the tester | Actual image, preview document, actual result, **M status**, video, tester, Manual/Automated, date, issue |
| S | both | Remark: notes on the case, and earlier attempts ("ครั้งก่อน Fail 24/12/2026 …") |
| T–V | the author | Source (BR/FR, ticket or spec), preconditions, Definition Status |

- **M, the result**: Pass, Fail, Pending, Blocked or Cancel. **Blank means Not Run.** Nothing else counts.
- **V, the case itself**: Ready = steps, data, expected result and source are all there and nothing in it waits for an answer. Draft = still being written. Pending = waits for an answer, with `[TBC]` where the answer goes. It isn't the BA's approval of the set; that shows in the revision (D0.1, then 1.0).
- **C, the type**: Negative when the system should refuse or nothing should happen, otherwise Positive. A case that still waits for an answer has a type too.
- **P**: Automated when Claude or a script did the steps, Manual when a person did. O says who, with the alias that was signed in: `Claude (Creator1)`.
- A tester reads from the left and may never reach U. When a case needs something prepared, open the steps with it: "ก่อนเริ่ม: AP01 สถานะ Pending Approval ถึงคิว Approver1".
- In a Master, J–R and the round's details stay empty.
- Progress = (Pass + Fail + Blocked + Cancel) ÷ all cases. Pass rate = Pass ÷ (Pass + Fail). Neither says the system is ready.

## Columns of a TD sheet

Column G of the TS sheet names the ones a case uses: "TD01: documentName, input / reason".

| Column | What goes in |
|---|---|
| `testerUser`, `creatorUser` | Who does the case, and who made the document when that is someone else. Aliases |
| `documentName` | Alias from `Ref_Test_Document` |
| `sourceSystem`, `referenceId` | The system the data comes from, and its ID there (employee, PO, request) |
| `userRole`, `company` | The role and company the case runs under |
| `testValue`, `input / reason` | A value to pick or enter; a text to type, such as the reject reason |
| `testDate / condition`, `configuration` | A date or state the case needs (expired, over the limit); the Back Office setting that must be on |
| `expectedStatus`, `expectedDocStatus` | The person's status after the case; the document's status |
| `testFiles`, `remark` | Files to upload; anything else |

## The script

`scripts/workbook.py` does the mechanical part and keeps formulas, lists, colours and numbering whole. Write the content as JSON (the format is at the top of the script), then run it from the project folder:

```bash
S=<this skill's folder>
python3 $S/scripts/workbook.py fill $S/assets/Test_Script_Template.xlsx cases.json 06_test/TestScript_x_D0.1.xlsx
python3 $S/scripts/workbook.py run 06_test/TestScript_x_D0.1.xlsx 06_test/Run_UAT_R1.xlsx --env UAT --id UAT-R1 --url https://…
python3 $S/scripts/workbook.py record 06_test/Run_UAT_R1.xlsx results.json          # only the cases named in the file
python3 $S/scripts/workbook.py record 06_test/Run_UAT_R1.xlsx retest.json --again   # keeps the earlier result in Remark
python3 $S/scripts/workbook.py check 06_test/Run_UAT_R1.xlsx
python3 $S/scripts/workbook.py report 06_test/Run_UAT_R1.xlsx
```

- `fill` adds test sets beyond the six in the template and rows beyond the fifty per set. `refs` in the JSON fills the Ref sheets and takes out the ones left empty; `expect_images` puts pictures in column I. Give each set a short `name`, since a sheet name holds 31 characters.
- `run` names the cases that aren't Ready. Settle them before the file goes out, or add `--ready-only` to leave them out of the round. A URL or build that isn't known yet becomes `[TBC]`; the test date is filled in from the results.
- `check` compares what is in the sheets with what the Summary counts, and names wrong statuses and types, results in a Master, a Ready case with a `[TBC]`, results without a reason or evidence, evidence files that aren't there, and empty Ref sheets. The tile **ตรวจยอด** on the Summary shows the counts in Excel: anything but "ครบ" means the totals can't be trusted yet.
- Rows or sheets added by hand in Excel: run `sync` afterwards.

## House habits for the file

- Edit only the agreed file. A set that has been delivered (such as the SIT set) is frozen; the next round is a new copy.
- Make a timestamped backup first (`record` does), and look for a lock file `~$<name>` next to it: somebody has it open, and Excel would save the whole file over any other change.
- Never overwrite rows that other testers filled in.
- If cases get renumbered, keep a map from old to new numbers and fix every reference to them, in every file.
- After writing, look at the Summary and every changed row and picture. To see it here: `python3 $S/scripts/fonts.py FILE`, then LibreOffice to PDF; every sheet is set to one page wide.
- Before it goes to the customer: `python3 $S/scripts/check_copy.py FILE --words "…"` with the names of other customers.
- Evidence pictures are named by case ID and kept in `06_test/evidence/<run>/`, next to the workbook. A picture from another round or a mock-up is never evidence for this one.
