# Source material

แต่ละครั้งอาจได้ source ครบทุกชนิด บางชนิด หรือไม่มีเลย ต้องรู้ว่าอันไหนตอบหัวข้อไหนได้ และอันไหนตอบไม่ได้

## source ไหนตอบหัวข้อไหน

| หัวข้อใน template | source หลัก | สำรอง |
|---|---|---|
| Task Description | feature list (คอลัมน์คำอธิบาย) | BRD Objectives · transcript decision |
| Business Problem | BRD Project Background / Objectives | transcript (คนบ่นเรื่องอะไร) |
| Current Behavior | **User manual** (Back office / Web portal) | As-Is architecture · transcript |
| Expected Behavior | To-Be architecture · BRD Requirement | transcript decision |
| Requirements | BRD Requirement (มี BR-ID) | transcript decision |
| Edge Cases | BRD Requirement + user manual | สถานการณ์คิดเองได้ แต่พฤติกรรมของระบบต้องมี source |
| Out of Scope | BRD Scope of Work | ของที่ถูกปฏิเสธใน transcript |
| Acceptance Criteria | AC ใน spec ของ product ถ้ามี (ฉบับ Draft ใช้ได้) · derive จาก Requirements | — |
| พฤติกรรมมาตรฐานของ product | spec หรือ KB ของ product ถ้ามี (ฉบับ Draft ใช้ได้) | decision ที่มีอยู่ |
| Screenshot or Figma link | Figma frame | screen ใน BRD |
| Open Question | ทุกจุดที่ source ขัดกันหรือขาด | — |

## น้ำหนักของแต่ละ source

**BRD** — หนักที่สุดเรื่อง scope เมื่อผ่านการเห็นชอบแล้ว ฉบับ Draft ยังไม่ใช่ข้อตกลง

ไฟล์ที่ BA ส่งมาคือฉบับที่ใช้ ไม่ต้องถามว่าอัปเดตหรือยัง ถ้าในโฟลเดอร์มีเลขเวอร์ชันใหม่กว่าให้บอกหนึ่งบรรทัด จุดที่ขัดกับ decision หลังวันที่ของ BRD ให้ยกเฉพาะจุดนั้น ไม่ต้องหยุดทั้งงาน

**Spec ของ product และ KB** — ใช้กับพฤติกรรมมาตรฐานได้ทันที ฉบับ Draft หรือไม่มีวันที่รีวิวก็ใช้ได้ บอกหน้าและเวอร์ชันที่ใช้ แต่ไม่ใช่หลักฐานว่าลูกค้าเห็นชอบ

**Meeting transcript** — ใหม่ที่สุด แต่ดิบที่สุด ต้องแยก decision ออกจาก discussion ก่อนใช้ (ดู `mom-handling.md`)

**User manual** — หลักฐานว่าระบบ**ทำอะไรได้จริงวันนี้** เป็น source ที่ดีที่สุดสำหรับ Current Behavior ซึ่งเป็นช่องที่ transcript แทบไม่เคยตอบ

  ข้อควรระวัง: user manual บอกสิ่งที่ระบบทำได้ ไม่ใช่สิ่งที่ระบบ**ควร**ทำ ห้ามแปลงเป็น requirement

**Figma** — หลักฐานว่าหน้าจอหน้าตายังไง ไม่ใช่การตัดสินใจ **ดีไซน์ที่ยังไม่ผ่านการ approve ไม่ใช่ requirement** ถ้าเห็น field ในดีไซน์ที่ไม่มีใน BRD ให้ยกเป็น Open Question ไม่ใช่เขียนเป็น requirement

  **ข้อยกเว้น — งาน design change** (แก้ modal, ปรับ layout, ทำให้ตรง design system) ตัวดีไซน์คือสิ่งที่ตัดสินใจแล้ว Figma จึงเป็น source of truth ได้ แต่เฉพาะ **ความต่างที่มองเห็นบนเฟรม** เท่านั้น business rule ที่เห็นบนเฟรมยังต้องมี source อื่นยืนยันเสมอ · ดู `template-design-change.md`

**Feature list** — ชื่อฟีเจอร์ + คำอธิบายสั้น ๆ หนึ่งคอลัมน์

ใช้ได้สองอย่าง:

1. **ขอบเขตของ Phase A** — บอกว่ามีเรื่องอะไรบ้างและเรียกว่าอะไร ส่วนจำนวนใบมาจากกฎ "กี่ Story" กับ "แยก FE / BE" ใน `SKILL.md`
2. **Task Description** — คำอธิบายสั้นในคอลัมน์นั้นตอบหัวข้อนี้ได้ตรง ๆ ขยายจากประโยคเดียวเป็น 1–3 ประโยคได้ ตราบใดที่ไม่เติมพฤติกรรมที่ไม่ได้เขียนไว้

**ตอบได้แค่นั้น** คำอธิบายหนึ่งบรรทัดไม่ใช่ requirement ไม่ใช่ business problem ไม่ใช่ acceptance criteria

- `"ผู้ใช้ดาวน์โหลดใบลาเป็น PDF ได้"` → Task Description ได้ · Requirement **ไม่ได้** เพราะไม่รู้ว่าใครดาวน์โหลดได้ จากหน้าไหน เงื่อนไขอะไร
- ถ้า BRD มี Requirement ของฟีเจอร์นั้น ให้ใช้ BRD เป็นเนื้อ แล้ว feature list เป็นแค่ชื่อกับ description
- ถ้าไม่มีทั้ง BRD และ spec รองรับ ให้ทำเครื่องหมาย `shell — ยังไม่มี spec` แล้วไม่เขียนเต็ม

ห้ามแปลงคำอธิบายหนึ่งบรรทัดให้เป็น ticket เต็มใบด้วยการเดาส่วนที่เหลือ นั่นคือวิธีที่ ticket ปลอมเกิดขึ้น

## ลำดับเมื่อขัดกัน

ดูก่อนว่าใครมีอำนาจตัดสินเรื่องนั้น แล้วค่อยดูว่าอันไหนใหม่กว่า

1. สิ่งที่ผู้มีอำนาจตัดสินแล้ว (ยืนยันในแชต หรือใน transcript ที่ตกลงกันแล้ว ระบุวันที่)
2. BRD หรือ CR ที่อนุมัติแล้ว
3. spec ของ product หรือ KB สำหรับพฤติกรรมมาตรฐาน

ระบบทำไม่ตรงกับที่ตกลงไว้ ห้ามแก้ expected ให้ตรงกับของที่ผิด

**user manual กับ Figma ไม่เคย override เจตนา** — มันเป็นหลักฐานสถานะ ไม่ใช่ข้อตกลง ถ้ามันขัดกับ BRD แปลว่าระบบไม่ตรงเอกสาร ซึ่งเป็น Open Question ไม่ใช่เหตุให้แก้ requirement

ขัดกันจริงห้ามเลือกข้างเงียบ ๆ เขียนทั้งสองฝั่งลง Open Question พร้อมระบุว่ามาจาก source ไหน

การอ้าง `(ที่มา: BRD D1.0 หัวข้อ 7.4.2)` ในทุก requirement มีไว้ให้ dev กับ QA เปิดกลับไปหาต้นทางได้ รายละเอียดของแต่ละไฟล์อยู่ใน `sources.md` ของโปรเจกต์

## Coverage — แสดงพร้อมร่างเมื่อมีช่องสำคัญขาด

```
source ที่ได้รับ
· BRD_ABC_D1.0 · transcript 20 ส.ค. · user manual Back office

ตอบได้
· Business Problem — BRD Background
· Current Behavior — user manual หน้า 12
· Requirements — BRD BR-031, BR-032 + decision จาก transcript

ยังขาด
· Screenshot — ไม่มี Figma frame
· Edge case เรื่องสิทธิ์ — ไม่มี source ไหนพูดถึง
```

ช่องที่ขาดจะกลายเป็น Open Question หรือคำถามกลับ ไม่ใช่ที่ให้เดา

## สองโหมด

### โหมด A — งานเพิ่มเติม / discussion

มีระบบอยู่แล้ว ได้ transcript เป็นหลัก อาจมี BRD หรือ user manual ประกอบ

ปกติออก 1–3 ใบ · Current Behavior ต้องมีที่มาจริง (ระบบจริง, user manual หรือ transcript) ไม่รู้ให้เป็น Open Question

### โหมด B — เริ่ม project ใหม่

feature list เป็นตัวตั้ง มี BRD เป็นฐาน เช็คก่อนว่าข้อไหน product มีอยู่แล้ว ของที่เป็น Standard ไม่ต้องออกใบ

- Current Behavior บอกว่าวันนี้ลูกค้าทำอย่างไร (เช่น ใช้กระดาษกับอีเมล) เขียน `ยังไม่มีระบบรองรับ` ได้เมื่อเช็คแล้วว่า product ก็ยังไม่มี
- Phase A เสนอ **ทั้งลิสต์** ให้เห็นภาพรวมก่อน แต่ **เขียนเต็มไม่เกิน 5 ใบต่อรอบ** ให้ user เลือกว่าเอาชุดไหนก่อน
- feature ที่ไม่มี requirement หรือ spec หนุน ให้ทำเครื่องหมาย `shell — ยังไม่มี spec` แล้ว **ไม่เขียนเต็ม** เพราะจะได้ ticket ที่เป็น Open Question ล้วน — คำอธิบายหนึ่งบรรทัดใน feature list ไม่นับว่าเป็น spec
- requirement ที่มีแล้วแต่ค่าสำคัญยังไม่มี (เช่น ขนาดไฟล์สูงสุด) ไม่ใช่ shell ให้ใส่ `รอคำตอบ` พร้อมเลขคำถาม
- ไม่เสนอโครง Epic — จัดกลุ่ม Story ในตารางตามกลุ่มของ feature list ให้อ่านง่ายเท่านั้น การผูกหรือสร้าง Epic เป็นหน้าที่ของ BA

โหมด B ที่ทำเต็มทั้ง 30 ใบรวดเดียวคือความผิดพลาดที่แพงที่สุดของ skill นี้ — ได้ ticket สวยที่ไม่มีใครใช้ได้ และต้องรื้อทั้งชุดตอน spec นิ่ง
