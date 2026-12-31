---
name: ba-jira-ticket
description: Turn a feature spec, meeting minutes (MOM) or bug report into BA-format Jira tickets - sorts decisions from discussion, proposes a ticket breakdown, writes each ticket in Thai with a fixed template and acceptance criteria, splits work into [FE]/[BE] Stories (Bugs stay type Bug, split by team), then creates them in Jira after explicit confirmation. Never handles Epics. Use this whenever the user asks to เขียน ticket, ทำ jira, แตก task, สร้าง issue, เขียน BA ticket, ตัด task จาก spec, แปลง MOM เป็น task, write a Jira story or bug from a spec or meeting notes, ตอบ ticket, or ร่างอีเมลตอบ - even with no verb at all. Also covers the support-ticket bug flow (ask for the ticket number, draft the reply email, split Improvement items into Bug/Story). Scattered, unconsolidated BRD/FRD material goes to feature-spec-compiler first. NOT for writing the spec itself, Jira search, transitions, assignment or sprints.
---

# BA Jira Ticket

เขียน Jira ticket ในมุม Business Analyst — อธิบาย **ความต้องการทางธุรกิจและพฤติกรรมที่คาดหวัง** ไม่ใช่วิธี implement

อ่าน `references/house-rules.md` หนึ่งครั้งต่อ session ถ้ายังไม่มี skill BA ตัวอื่นอ่านไปแล้ว

ลำดับงาน: **แยกกอง → เสนอใบ → เขียนเต็ม → preview → ยืนยัน → สร้างจริง**

- งานใบเดียวหรือ scope ชัดเจน เขียนร่างได้เลย ไม่ต้องหยุดรอที่ขั้นเสนอใบ
- ขั้น preview กับการยืนยันก่อนสร้างใน Jira ข้ามไม่ได้ ไม่ว่างานจะเล็กแค่ไหน
- ขอแค่ร่าง จบที่ไฟล์ร่าง ไม่ต้องต่อ Jira ไม่ต้องรู้ projectKey และไม่ต้องทำ payload

## Input นี้ใช่งานของ skill นี้ไหม

source material มีหลายชนิด แต่ละครั้งอาจได้ครบ ได้บางส่วน หรือไม่ได้เลย

| source | ตอบหัวข้อไหนได้ |
|---|---|
| BRD (Background, Objectives, Scope, As-Is/To-Be, Screen, Requirement) | เกือบทุกหัวข้อ — หนักสุดเรื่อง scope |
| MOM หรือ meeting transcript | decision, Open Question, ของที่ถูกปฏิเสธ |
| Feature spec หรือ KB ของ product ถ้ามี (ฉบับ Draft ใช้ได้) | พฤติกรรมมาตรฐานของ product, requirement และ AC ที่มีอยู่แล้ว |
| User manual (Back office / Web portal) | **Current Behavior** เป็นหลัก |
| Figma | Screenshot + หลักฐานหน้าจอ · เป็น requirement ได้เฉพาะงาน design change |
| Feature list (ชื่อ + คำอธิบายสั้น) | รายชื่อเรื่องใน Phase A + Task Description · ไม่ใช่ requirement |

รายละเอียดว่า source ไหนตอบหัวข้อไหน น้ำหนัก และลำดับเมื่อขัดกัน อยู่ใน `references/source-rules.md` — **อ่านทุกครั้งที่ได้ source มากกว่าหนึ่งชนิด**

| กรณีอื่น | ทำอะไร |
|---|---|
| bug report / ปัญหาหน้างาน | ข้าม Phase A แล้วเขียนด้วย `template-bug.md` ถ้าผู้ใช้หรือลูกค้าเป็นคนแจ้ง ดู "Bug จาก Support Ticket" ด้านล่างก่อน |
| ไอเดีย 1–2 ประโยค ไม่มี source | ค้นไฟล์ของโปรเจกต์กับ KB ก่อน ร่างเฉพาะส่วนที่มี source ที่เหลือถามกลับ |
| ขอค้น ticket / ย้ายสถานะ / assign / จัด sprint | ไม่ใช่ skill นี้ |

## Bug จาก Support Ticket

ใช้กับ bug ที่ผู้ใช้หรือลูกค้าแจ้งเข้ามา ถามหนึ่งครั้งว่า **มีการเปิด Support Ticket มาก่อนหรือไม่** ส่วน bug ที่ทีมเจอเองตอนเทส ไม่ต้องถาม เขียนใบได้เลย

- **มี** → ขอเลข Ticket แล้วใส่เป็น label ของ Jira card ตามรูปแบบใน `references/jira-mapping.md` → Label convention จากนั้นเข้าสู่ขั้นตอนร่างอีเมลด้านล่าง
- **ไม่มี** → เขียนด้วย `template-bug.md` ตามปกติ ไม่ต้องร่างอีเมล ข้ามสองขั้นตอนถัดไป

### ร่างอีเมลตอบ Ticket

มี Support Ticket แล้ว ให้ช่วยร่างอีเมลตอบตาม fixed template ใน `references/email-reply.md` เสมอ (Issue / Root Cause / Workaround / Improvement) เขียนเป็นภาษาอังกฤษ ใช้ข้อมูลจาก source ที่ได้รับเท่านั้น — **Root Cause ห้ามเดา** ยังไม่มีคนยืนยันให้ใส่ `[TBC]` แล้วถามก่อนส่ง

### สร้าง Bug / Story จาก Improvement

แต่ละข้อใน Improvement ของอีเมล = สิ่งที่ยังไม่มีในระบบวันนี้ แตกเป็น Bug หรือ Story `[FE]` / `[BE]` ได้หลายใบจาก Support Ticket เดียว ตามกฎ "แยก FE / BE" ใน Phase A

- แบ่งตาม**คนที่ลงมือทำจริง** ไม่ใช่ 1 ข้อ Improvement = 1 ใบเสมอ ข้อเดียวที่ต้องแก้ทั้ง FE และ BE แตกเป็น 2 ใบ หลายข้อที่ทีมเดียวทำต่อเนื่องกันรวมเป็นใบเดียวได้
- ไม่ชัดว่าใครรับผิดชอบส่วนไหน ให้ร่างเป็นใบเดียวไว้ก่อน แล้วถามก่อนแตกใบ
- Bug ใช้ `template-bug.md` ส่วน Story ใช้ `template-feature.md`

**ก่อนสร้างใบ ต้องถามยืนยัน projectKey ก่อนเสมอ** — user อาจทำงานหลายบอร์ด ห้ามเดาจากบอร์ดที่เคยใช้ล่าสุดหรือใบก่อนหน้าในบทสนทนาเดียวกัน ดู `references/jira-mapping.md`

## ขอบเขตที่ skill นี้ไม่ยุ่ง

workflow และชื่อสถานะ · การ transition · assignee · sprint · priority ที่ไม่มีคนบอก

พวกนี้เป็นเรื่องของทีม ไม่ใช่ของ ticket writer ห้ามเสนอสร้างใบเพิ่มเพื่อ track สถานะ

## Phase 0 — Jira context

ใช้ตอนจะสร้างใบใน Jira จริงเท่านั้น ถ้าขอแค่ร่างให้ข้ามทั้งขั้น เริ่มจากอ่าน `references/jira-mapping.md` แล้วดูหัวข้อ Jira ใน `sources.md` ของโปรเจกต์ ค่าที่จดไว้แล้วไม่ต้องดึงซ้ำ

1. `getAccessibleAtlassianResources` → `cloudId`
2. ถาม project key (ห้ามเดา)
3. `getJiraProjectIssueTypesMetadata` → issue type ที่มีจริง
4. `getJiraIssueTypeMetaWithFields` → field ที่ required ต่อ type

## Phase 1 — รับ source แล้วรายงาน coverage

### 1.1 เลือกโหมด

- **โหมด A — งานเพิ่มเติม / discussion** มีระบบอยู่แล้ว ปกติออก 1–3 ใบ
- **โหมด B — เริ่ม project ใหม่** feature list เป็นตัวตั้ง เช็คก่อนว่า product มีอยู่แล้วหรือยัง ของที่เป็น Standard ไม่ต้องออกใบ เสนอทั้งลิสต์ให้เห็นภาพรวมก่อน แต่ **เขียนเต็มไม่เกิน 5 ใบต่อรอบ** แล้วให้ user เลือกว่าเอาชุดไหนก่อน เปิด KB ไม่ได้ก็ร่างต่อได้ แต่ใส่คำถาม "เป็น Standard อยู่แล้วหรือยัง" เป็นข้อแรกของ Open Question และยังไม่สร้างใบจนกว่าจะเช็ค

ไม่ชัดว่าโหมดไหนให้ดูจากไฟล์ของโปรเจกต์ก่อน ยังไม่ชัดค่อยถาม กฎเต็มอยู่ใน `references/source-rules.md`

### 1.2 ถ้ามี MOM หรือ transcript ให้แยกกองก่อน

decision / discussion / คำถามค้าง — วิธีแยกอยู่ใน `references/mom-handling.md`

ของที่ถูกปฏิเสธในห้องประชุมไปอยู่ Out of Scope ไม่ใช่ทิ้ง

### 1.3 เช็คว่า source ตอบอะไรได้บ้าง

จับคู่ source ที่ได้กับหัวข้อใน template ถ้ามีช่องสำคัญที่ขาด ให้แสดงแบบนี้พร้อมกับร่าง

```
source ที่ได้รับ
· <ชื่อไฟล์> · <transcript ระบุวันที่>

ตอบได้
· <หัวข้อ> — <มาจากไหน>

ยังขาด
· <หัวข้อ> — ไม่มี source ไหนพูดถึง
```

**หัวข้อที่ขาดกลายเป็นคำถามกลับหรือ Open Question ไม่ใช่ที่ให้เดา**

หาไม่ได้บางช่อง เช่น Current Behavior ให้เขียนส่วนที่มี source แล้วยกช่องนั้นเป็น Open Question หยุดถามก่อนเขียนเฉพาะตอนที่ไม่มี requirement เลย และถามไม่เกิน 3 คำถาม (จำกัดเฉพาะคำถามที่ทำให้หยุดงาน คำถามค้างในใบกับในรายงานใส่ได้ครบ)

**อย่าถามซ้ำในสิ่งที่ source ตอบไปแล้วกลาย ๆ** ในโหมด A ถ้า transcript พูดถึงสถานะปัจจุบันอยู่ในบทสนทนา (เช่น "ตอนนี้ต้อง print หน้าจอเอา") ให้ใช้ได้เลย ไม่ต้องถามยืนยัน — ถามเฉพาะตอนที่ไม่มีอะไรให้จับจริง ๆ

## Phase A — เสนอใบ

### ไม่ยุ่งกับ Epic

skill นี้**ไม่ค้น ไม่เสนอ ไม่สร้าง และไม่ผูก Epic** — ไม่ใส่ `parent` ใน payload ไม่มีแถว Epic ในตารางที่เสนอ BA ผู้สร้างจะตัดสินใจเองหลังสร้างใบว่าจะผูก Epic เดิมหรือสร้าง Epic ใหม่

ถ้า user สั่งให้ผูก Epic เองพร้อมระบุ key มาชัด ใส่ `parent` ตามนั้นได้ แต่ไม่ค้นหรือเสนอ Epic ให้เอง

### กี่ Story

แยกเป็นคนละ Story เมื่อเข้าอย่างน้อย 1 ข้อ

- deploy หรือ test แยกกันได้
- คนละ actor / role
- คนละ business rule ที่เปลี่ยนแปลงอิสระต่อกัน
- คนละระบบ (เช่น back office กับ portal — ระบบเดียวกันคนละหน้าไม่นับ)

**ห้ามแตก** เพราะ: คนละหน้าจอแต่ rule เดียวกัน · คนละ field ในฟอร์มเดียวกัน · อยากดูสถานะของแต่ละ role

### แยก FE / BE

งานทุกใบออกเป็น **Story** (ไม่ใช้ type Task) และติด tag ของทีมที่ลงมือ `[FE]` หรือ `[BE]` — ยกเว้น bug ที่คงเป็น type **Bug**

- งานที่ต้องแก้ทั้งสองฝั่ง → แตกเป็น 2 ใบ ใบละทีม แล้วผูกกันด้วย `Relates`
- งานที่ทีมเดียวทำ → ใบเดียว
- Bug ที่ต้องแก้ทั้งสองฝั่ง → แตกเป็น Bug 2 ใบ ใบละทีม ผูก `Relates` เหมือนกัน
- **ไม่รู้ว่าฝั่งไหนรับผิดชอบส่วนไหน ห้ามเดา** — ร่างเป็นใบเดียวไว้ก่อน ขึ้นต้นชื่อด้วย `[TBC]` แล้วถามก่อนแตกใบ ใบ `[TBC]` ยังสร้างใน Jira ไม่ได้ source ส่วนใหญ่ไม่บอกเรื่องนี้ และการแบ่งผิดทำให้ใบหนึ่งกลายเป็นงานที่ไม่มีใครทำ
- **รู้แค่บางส่วน** เช่น dev บอกว่าอีเมลเป็นงาน BE หน้าจอเป็นงาน FE แต่ไม่ได้พูดถึงการเปลี่ยนสถานะ → แตกใบตามที่รู้ ส่วนที่ยังไม่มีใครบอกให้ใส่ในใบที่ใกล้ที่สุด พร้อม Open Question ว่าทีมไหนทำ

แต่ละใบที่แตกออกมาต้องอ่านเข้าใจได้ในตัวเอง:

- **Business Problem** ใช้ร่วมกันได้ทั้งสองใบ เพราะเป็นปัญหาเดียวกัน
- **Task Description / Requirements / Acceptance Criteria** เฉพาะส่วนที่ทีมนั้นส่งมอบ — ยังเขียนเป็นพฤติกรรมที่สังเกตได้ ไม่ใช่วิธี implement (ฝั่ง BE สังเกตจากข้อมูลหรือเอกสารที่ระบบสร้าง ฝั่ง FE สังเกตจากหน้าจอ)
- **Out of Scope** ระบุส่วนของอีกทีมว่าอยู่ในใบคู่ `ส่วนหน้าจอ (อยู่ในใบ [FE] ...)` ให้ dev รู้ว่าไม่ใช่ของที่หายไป

### ไม่มี sub-task

ห้ามสร้าง sub-task ไม่ว่ากรณีใด

**ไม่มีใบ `[QA]` และ `[BA]`** — QA อยู่ใน Acceptance Criteria ของ Story ส่วนงาน BA ที่ค้างคือ Open Question ไม่ใช่ใบ

### ตารางที่เสนอ

| # | Summary | Type | ทำไมแยกใบ | ที่มา | Link | รอบนี้ |
|---|---|---|---|---|---|---|
| 1 | [BE] Web portal > Leave request > Download as PDF | Story | ส่วน BE | MOM 20 ส.ค. 2569 | Relates #2 | เขียนเต็ม |
| 2 | [FE] Web portal > Leave request > Download as PDF | Story | ส่วน FE | MOM 20 ส.ค. 2569 | Relates #1 | เขียนเต็ม |
| 3 | [FE] Web portal > Leave request > Save as draft | Story | คนละ business rule | BRD D1.0 หัวข้อ 3.1.4 | — | รอบถัดไป |
| 4 | [TBC] Web portal > Leave request > Attachment limit | Story | คนละ business rule | BRD D1.0 BR-160 ค่ายังเป็น [TBC] | — | รอคำตอบ Q3 |

ช่องรอบนี้ใช้ `เขียนเต็ม`, `รอบถัดไป`, `รอคำตอบ` พร้อมเลขคำถาม (มี requirement แล้วแต่ค่าสำคัญยังไม่มี) หรือ `shell` (ยังไม่มี spec)

งานหลายใบให้ **หยุดรอให้เลือก** ก่อนเขียนเต็ม ถ้า user บอกมาแล้วว่าเอาเรื่องไหนก่อน เขียนชุดนั้นได้เลย งานใบเดียวหรือ scope ชัดเจนก็เขียนร่างได้เลย

## Phase B — Figma

ใช้ภาพหน้าจอและลิงก์ที่มีอยู่แล้วใน BRD, spec หรือ deck ก่อน ถ้าใบไหนเกี่ยวกับหน้าจอแล้วยังไม่มี ค่อยถามว่าใช้เฟรมไหน ถามแยกรายใบ เพราะประชุมเดียวออกหลายใบแต่คนละหน้าจอ

ขอ **node link** (Copy link to selection ที่เฟรม) ไม่ใช่ลิงก์ไฟล์รวม

ถ้าเข้าถึง Figma ได้ ให้ดึงโครงเฟรมมาเขียนคำบรรยายหน้าจอลง description หนึ่งบรรทัด (มี field อะไร ปุ่มไหนอยู่ไหน) — **แนบไฟล์รูปเข้า Jira อัตโนมัติไม่ได้** MCP ไม่มี tool สำหรับ attachment ฉะนั้นคำบรรยายคือสิ่งที่ทดแทน แล้วรายงานตอนจบว่าใบไหนต้องไปแนบรูปเอง

## Phase C — เขียน ticket

### Summary

`[TAG] <ระบบ> > <หน้า/ฟีเจอร์> > <งาน>` ตาม convention บอร์ด ถ้ายังไม่มีบอร์ด `<ระบบ>` คือชื่อระบบที่ผู้ใช้เห็น (Web portal, Back Office) หรือชื่อโปรเจกต์

- Story ใส่ tag ของทีมที่ลงมือ `[FE]` / `[BE]` (ยังไม่รู้ทีมใส่ `[TBC]`) · Bug ใส่ `[BUG]` แล้วระบุทีมที่รับผิดชอบในบรรทัดแรกของ Task Description `ทีมที่รับผิดชอบ: FE` หรือ `BE`
- 2–3 ชั้น ไม่เกินนี้
- ยาวไม่เกิน 80 ตัวอักษร
- ไม่ต้องเลี่ยงคำเชิงเทคนิคในชื่อ — ชื่อมีไว้ให้หาเจอบนบอร์ด ส่วนการแยก business กับ solution บังคับใน description

### Body

- Feature / Product change → `references/template-feature.md`
- Bug / Refactor → `references/template-bug.md`
- **Design change** (แก้ modal, ปรับ layout, ทำให้ตรง design system) → `references/template-design-change.md`

ตัวอย่างเต็มอยู่ใน `references/example-full.md`

### ไฟล์ร่าง

`05_spec/Jira_[โปรเจกต์]_[เรื่อง]_v0.1.md` ไฟล์เดียวต่อชุดที่คุยกัน เรียงแบบนี้: ตารางใบที่เสนอทั้งหมด, coverage ของ source (1.3), แล้วใบที่เขียนเต็มทีละใบ

````
## ใบ #1

**Summary** `[BE] Web portal > Leave request > Download as PDF`

**Type** Story · **Label** `ba-draft` · **Link** Relates #2

**ก่อนสร้างใน Jira** ต้องได้คำตอบ Q1

```markdown
# [BA] Task Description
...
```
````

ร่างเสร็จแล้วรัน `python3 scripts/check_tickets.py ไฟล์ร่าง.md` สคริปต์ตรวจข้อที่นับได้ใน Quality gate ให้ ข้อที่ต้องอ่านเอาความหมายยังตรวจเอง

## กฎการเขียนเนื้อหา

### ห้ามประดิษฐ์ requirement

ใช้ได้เฉพาะสิ่งที่มีในแหล่งข้อมูล ห้ามคิดเอง: business rule, พฤติกรรม UI, validation, permission, error message, ค่าสถานะ, โครงสร้างข้อมูล

ไม่รู้ = Open Question ไม่ใช่เดาให้ดูสมบูรณ์

### แยก business ออกจาก solution

- ✅ `ผู้ใช้ต้องค้นหารายการตามช่วงวันที่ได้`
- ❌ `FE เพิ่ม date picker แล้ว BE ทำ endpoint /transactions/search`

Business Problem อธิบาย **ทำไมต้องทำ** ไม่ใช่ **จะทำอะไร**

### Traceability

ทุก requirement ต่อท้ายด้วยที่มา `(ที่มา: MOM 20 ส.ค. 2569 / BRD D1.0 BR-014)` ใส่ปีของ MOM และเวอร์ชันของ BRD ด้วย เขียนที่มาไม่ได้แปลว่ากำลังประดิษฐ์ — ตัดออกแล้วยกไป Open Question

### แหล่งข้อมูลขัดกัน

ดูก่อนว่าใครมีอำนาจตัดสินเรื่องนั้น แล้วค่อยดูว่าอันไหนใหม่กว่า

1. สิ่งที่ผู้มีอำนาจตัดสินแล้ว (ยืนยันในแชต หรือใน transcript ที่ตกลงกันแล้ว)
2. BRD หรือ CR ที่อนุมัติแล้ว
3. spec ของ product หรือ KB (ฉบับ Draft ใช้ได้) สำหรับพฤติกรรมมาตรฐาน

- BRD ที่ BA ส่งมาคือฉบับที่ใช้ ไม่ต้องถามว่าอัปเดตหรือยัง แต่ BRD ที่ยังเป็น Draft ไม่ได้แปลว่าลูกค้าเห็นชอบแล้ว
- ระบบทำไม่ตรงกับที่ตกลงไว้ = bug หรือ Open Question ห้ามแก้ expected ให้ตรงกับของที่ผิด

**user manual กับ Figma ไม่เคย override เจตนา** — เป็นหลักฐานสถานะ ไม่ใช่ข้อตกลง ขัดกับ BRD เมื่อไหร่แปลว่าระบบไม่ตรงเอกสาร ซึ่งเป็น Open Question

**ห้ามเลือกข้างเงียบ ๆ** ขัดกันจริงให้เขียนทั้งสองฝั่งลง Open Question พร้อมระบุ source และเวอร์ชัน

### ภาษา

เนื้อหาไทย ศัพท์เทคนิคอังกฤษ · หัวข้อ `[BA] ...` คงภาษาอังกฤษเสมอ · ห้าม output comment หรือ placeholder จาก template · ใช้ ` — ` คั่นคำถามกับชื่อคนรับได้ (กฎห้ามขีดยาวมีไว้สำหรับเอกสารที่ส่งลูกค้า)

## Phase D — preview แล้วค่อยสร้าง

1. แสดง payload เต็ม: `projectKey`, `issueTypeName`, `summary`, `description`, `additional_fields`
2. เช็คซ้ำ — `searchJiraIssuesUsingJql` ด้วย `project = X AND summary ~ "คำสำคัญ" AND created >= -30d` เจอใบคล้ายกันให้ถามก่อน
3. **รอคำยืนยันชัดเจน** ห้ามตีความคำว่า "โอเค" ที่ตอบเรื่องอื่นเป็นการอนุมัติ หลายใบให้ยืนยันเป็นชุดพร้อมระบุเลข
4. `createJiraIssue` ทีละใบ `contentFormat: "markdown"` ไม่ใส่ `parent` (ไม่ผูก Epic)
5. `createIssueLink` — ใบ FE กับ BE ที่แตกจากงานเดียวกันผูก **`Relates`** เสมอ ใบอื่นใช้ `Relates` เป็น default ใช้ `Blocks` เฉพาะที่ลำดับมีผลจริง และต้องเสนอพร้อมเหตุผลหนึ่งบรรทัดให้ยืนยันก่อน
   ทิศของ Blocks: `inwardIssue` = ใบที่ขวาง `outwardIssue` = ใบที่ถูกขวาง
6. คืน issue key + รายการใบที่ต้องไปแนบรูปเอง + เตือนว่ายังไม่ได้ผูก Epic ให้ BA ผูกเอง

### Guardrail

- default คือ dry-run ยังไม่ได้คำยืนยันให้สร้าง ก็แสดง payload อย่างเดียว
- ห้าม transition, assign, ใส่ sprint
- ห้ามแก้ ticket ที่มีอยู่เว้นแต่ user ระบุ key มาเอง
- `description` ไม่เกิน 32,000 ตัวอักษร เกินแปลว่าแตกใบไม่พอ
- link ทุกชนิดไม่อยู่ใน description ยกเว้น Figma และ screenshot
- label / priority / component ส่งผ่าน `additional_fields` เท่านั้น
- ติด label `ba-draft` ถ้ายังมี Open Question ค้าง

## Quality gate

1. ทุก requirement ไล่กลับไปหาที่มาได้
2. Business Problem ไม่มี solution ปน
3. Current Behavior เป็นสถานะปัจจุบันจริง มีที่มา ไม่รู้ให้เป็น Open Question
4. Edge case มีเฉพาะที่เกี่ยวข้องจริง และโยงกลับไป requirement ได้ ไม่ต้องเติมให้ครบจำนวน
5. ทุก requirement มี AC อย่างน้อย 1 ข้อ
6. ของที่ไม่รู้อยู่ใน Open Question ไม่ได้ถูกเดาให้เต็ม
7. ของที่ถูกปฏิเสธในที่ประชุมอยู่ใน Out of Scope ไม่ได้หายไป
7b. ไม่มี requirement ที่มาจาก Figma หรือ user manual เพียงลำพัง — ยกเว้นงาน design change ที่ derive ความต่างจากเฟรมได้ (business rule ยังห้าม)
8. หัวข้อครบตาม template ไม่มี comment หลุด
9. Summary เป็น breadcrumb และไม่เกิน 80 ตัวอักษร
10. ไม่มี sub-task และไม่มี Epic ในผลลัพธ์ · ไม่มี `parent` ใน payload เว้นแต่ user ระบุ Epic key มาเอง
11. ใบที่จะสร้างเป็น Story `[FE]` / `[BE]` หรือ Bug ที่ระบุทีม · งานสองฝั่งแตกเป็นสองใบผูก `Relates` · ไม่มีใบ type Task · ใบที่ยังไม่รู้ว่าทีมไหนทำ ยังไม่สร้าง
12. รอบนี้เขียนเต็มไม่เกิน 5 ใบ นับเป็นใบ ไม่ใช่เรื่อง คู่ FE/BE คือ 2 ใบ ถ้าจะเกินให้ยกทั้งคู่ไปรอบถัดไป

## Reference

| ไฟล์ | อ่านเมื่อไหร่ |
|---|---|
| `references/template-feature.md` | เขียน Feature / Product change |
| `references/template-bug.md` | เขียน Bug / Refactor |
| `references/email-reply.md` | bug มาจาก Support Ticket → ต้องร่างอีเมลตอบก่อนสร้างใบ |
| `references/template-design-change.md` | งานแก้ดีไซน์ที่มี Figma เป็นตัวตั้ง |
| `references/source-rules.md` | ได้ source มากกว่าหนึ่งชนิด · เลือกโหมด · source ขัดกัน |
| `references/mom-handling.md` | input มี MOM หรือ meeting transcript |
| `references/jira-mapping.md` | ทุกครั้งก่อนยิง MCP ร่างอย่างเดียวไม่ต้องอ่าน |
| `references/example-full.md` | ตัวอย่างเต็ม MOM → ticket → payload |
