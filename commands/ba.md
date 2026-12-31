---
description: ทำเอกสารของ project หรือพิมพ์เฉยๆ เพื่อดูว่าทำอะไรได้ และงานถึงไหนแล้ว
argument-hint: "[งานที่อยากได้]"
disable-model-invocation: true
---

Request: $ARGUMENTS

**With a request:** load the ba-agent skill and act as the project's BA for it. Read the project's STATUS.md first if there is one.

**Without one:** look for STATUS.md in the open folder, change nothing, and give one of these two answers. Load the ba-agent skill once the user picks something.

- **There is a STATUS.md:** the project's name and the date of its last update, then one line each for ทำแล้ว, รอ (whom, and for what) and ทำต่อได้เลย. End with: พิมพ์ "ทำต่อ" หรือบอกงานอื่นที่อยากทำ
- **There is none:** show the text from "ผมช่วยทำเอกสารของ project" to the end of this file, as it stands. If a folder is open and has documents in it, put one line above it: which ones are there and what can be made from them next, such as "เจอ BRD กับ MOM ใน folder นี้ ทำ spec หรือ test script ต่อได้เลย".

ผมช่วยทำเอกสารของ project ได้ตามนี้ พิมพ์ประโยคเดียวได้เลย

| อยากได้ | พิมพ์ว่า | File หลักที่ใช้ |
|---|---|---|
| Kickoff | `/ba ทำ deck kickoff ของลูกค้า X` | Feature List กับ Manday |
| Requirement | `/ba ทำ deck requirement ครั้งที่ 1 ของลูกค้า X เรื่อง login` | deck kickoff |
| User Journey | `/ba ทำ deck user journey กับหน้าจอ ให้ลูกค้า X ยืนยัน` | deck requirement หรือ MOM |
| MOM | `/mom ทำ MOM ประชุมครั้งที่ 5` | transcript หรือ note กับ slide |
| BRD | `/brd ทำ BRD ระบบขออนุมัติของลูกค้า X เล่มภาษาไทย` | deck kickoff กับ MOM |
| Spec | `ทำ spec feature X จาก BRD` | BRD |
| Jira ticket | `แตก ticket จาก MOM นี้` | MOM หรือ spec |
| Test Script | `/test เขียน test case จาก spec feature X` | spec หรือ BRD |
| คู่มือ | `/manual ทำคู่มือผู้อนุมัติของระบบ X` | link DEV/UAT กับบัญชีทดสอบ |

กด + > Add folder เลือก folder ของลูกค้าก่อน ถ้า file ไม่ครบก็เริ่มได้ ที่ขาดผมจะถาม

ถ้าเป็น project ใหม่ พิมพ์ `/ba เริ่ม project ใหม่ ลูกค้า X` แล้วผมจะจัด folder ให้

อยากเริ่มจากอันไหน
