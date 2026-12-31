# Template — Support Ticket Email Reply

ใช้เมื่อ bug ที่กำลังเขียนมาจาก Support Ticket ที่มีคนเปิดเข้ามา (มีเลข ticket อ้างอิงจาก user)

## Output template

```
Dear [Recipient Name],

We apologize for any inconvenience caused.

Regarding the issue where <อาการโดยย่อ>, please find the details below:

Issue:
<อาการที่ user เจอ — อ้างอิง document / record ที่เกี่ยวข้องถ้ามี เช่น Document Code>

Root Cause:
<สาเหตุ — เฉพาะที่มีคนยืนยันแล้วเท่านั้น>

Workaround:
<สิ่งที่ user ทำได้จริงตอนนี้ระหว่างรอ fix>

Improvement:
1. <ของที่จะแก้ ข้อ 1>
2. <ของที่จะแก้ ข้อ 2>

These improvements are planned to be included in an upcoming system deployment.

We apologize again for the inconvenience and appreciate your understanding.
```

## กฎการเขียน

- เขียนเป็นภาษาอังกฤษเสมอ ไม่ว่า source ที่ user ให้มาจะเป็นภาษาไทยหรือไม่
- **Root Cause ห้ามเดา** — ใช้ได้เฉพาะสิ่งที่ user ยืนยันมาแล้วในบทสนทนา ถ้ายังไม่มีคนยืนยันสาเหตุ ให้เขียน Issue กับ Workaround ก่อน แล้วถามกลับก่อนเติม Root Cause
- **Workaround ต้องเป็นสิ่งที่ user ทำได้จริงตอนนี้** (เช่น ปุ่ม/ฟีเจอร์ที่มีอยู่แล้วในระบบ) ไม่ใช่ improvement ที่ยัง deploy ไม่ได้
- ปรับ section ตามจริง — ถ้าไม่มี Workaround ที่ทำได้เลย ให้ระบุตรง ๆ ว่าต้องสร้างใหม่ ไม่ใช่ตัดหัวข้อทิ้ง
- แต่ละข้อใน **Improvement** คือของที่ระบบยังไม่รองรับวันนี้ — ข้อเหล่านี้คือ input สำหรับสร้าง Bug หรือ Story `[FE]` / `[BE]` ต่อ (ดู `SKILL.md` → "สร้าง Bug / Story จาก Improvement")
- ห้ามยัด solution เชิงเทคนิคที่ user ไม่ได้พูดเข้าไปใน Root Cause หรือ Improvement — ไม่รู้ = ถามกลับ ไม่ใช่เดาให้ครบ
