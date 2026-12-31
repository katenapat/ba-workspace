# Template — Bug / Refactor

ข้าม `# [BA] Spec` ทั้งก้อน ซึ่งแปลว่า Requirements / Edge Cases / Out of Scope หายไปด้วย

หัวข้อที่เคยอยู่ใต้ Spec คือ Acceptance Criteria, Screenshot or Figma link, Open Question **เลื่อนขึ้นมาเป็นระดับ `#`** เพราะไม่มีหัวข้อแม่ให้ซ้อนแล้ว

## Output template — Bug

```markdown
# [BA] Task Description

# [BA] Business Problem

# [BA] Current Behavior

**Steps to reproduce**

1.
2.
3.

**Environment**

**Frequency**

# [BA] Expected Behavior

# [BA] Acceptance Criteria

# [BA] Screenshot or Figma link

-

# [BA] Open Question

-
```

## Output template — Refactor

โครงเดียวกับ Bug แต่ตัด Steps to reproduce / Environment / Frequency ออก แล้ว:

- **Current Behavior** — พฤติกรรมปัจจุบันที่ต้องไม่เปลี่ยนหลัง refactor
- **Expected Behavior** — เหตุผลที่ต้อง refactor + ความคาดหวังเรื่อง non-regression
- **Acceptance Criteria** — เน้นพิสูจน์ว่าพฤติกรรมเดิมยังอยู่ครบ

## กฎการ output

เหมือน template-feature ทุกข้อ — ห้าม output comment, หัวข้อคงภาษาอังกฤษ, ไม่มีข้อมูลก็เว้นว่างไม่ลบหัวข้อ, Open Question ว่างใส่ `- ไม่มี`

## กฎเฉพาะของ Bug

**Expected Behavior ต้องมีที่มา** — ถ้า spec หรือ BRD ไม่ได้ระบุว่าพฤติกรรมที่ถูกคืออะไร ห้ามตัดสินเอง เขียนอาการไว้แล้วยกคำถามไป Open Question

**แยกอาการออกจากสาเหตุ** — BA เขียนสิ่งที่เห็น ไม่ใช่เดาว่าโค้ดพังตรงไหน `สถานะไม่อัปเดตหลังอนุมัติครบ` ไม่ใช่ `webhook ไม่ทำงาน` (กฎนี้ใช้กับ description เท่านั้น ส่วนชื่อ ticket ให้ตามธรรมเนียมทีม)

**ห้ามเปลี่ยน bug เป็นการ redesign** — เจอปัญหาอื่นระหว่างทางให้แยกเป็นอีกใบ ไม่ยัดรวม

**reproduce ไม่ได้** ให้เขียนตามที่ผู้แจ้งบอกพร้อมระบุว่ายังยืนยันไม่ได้ แล้วใส่ Open Question ว่าต้องการข้อมูลอะไรเพิ่ม

**Environment ต้องระบุระบบที่เจอ** — เขียนว่าเจอที่ `Dev` / `UAT` / `Prod` เสมอ (ต่อท้าย platform เดิมได้ เช่น "Web Portal — Prod") ไม่รู้ว่าเจอระบบไหน ห้ามเดา ให้ถามผู้แจ้ง ระหว่างรอเขียนส่วนที่รู้ไว้ก่อนแล้วยกเป็น Open Question และยังไม่สร้างใบจนกว่าจะรู้

**ทีมที่รับผิดชอบ** — บรรทัดแรกของ Task Description ระบุ `ทีมที่รับผิดชอบ: FE` หรือ `BE` ถ้าต้องแก้ทั้งสองฝั่งให้แตกเป็น Bug สองใบ ใบละทีม ผูก `Relates` ไม่รู้ว่าฝั่งไหนให้ร่างเป็นใบเดียวไว้ก่อน แล้วถามก่อนสร้าง ห้ามเดา

**Bug ไม่ผูก Epic** — skill ไม่ค้นและไม่ใส่ `parent` BA ผูกเองหลังสร้าง

**Severity / priority** ไม่เดา ถ้าไม่มีคนบอกให้ถามตอน preview payload — ส่งผ่าน `additional_fields` ไม่ใช่เขียนใน description

**มาจาก Support Ticket** — ถ้าผู้ใช้หรือลูกค้าเป็นคนแจ้ง ถามหนึ่งครั้งว่ามี Support Ticket เปิดมาหรือไม่ (bug ที่ทีมเจอเองตอนเทสไม่ต้องถาม) ถ้ามีให้ใส่เลข Ticket เป็น label (ดู `jira-mapping.md` → Label convention) และดูขั้นตอนร่างอีเมลใน `email-reply.md` ก่อนสร้างใบ
