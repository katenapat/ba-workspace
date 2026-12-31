# BA Workspace

Plugin ไว้ใช้กับ Claude สำหรับ BA ที่ต้องทำเอกสาร project เยอะๆ

ประชุมเสร็จก็ส่ง transcript ให้ Claude ทำ MOM ได้เลย พอมี MOM แล้วค่อยสั่งต่อเป็น BRD, Jira ticket, test case ยาวไปจนถึงคู่มือผู้ใช้ตอนปิดงาน เอกสารเกือบทุกแบบมี template เปล่าให้ ถ้าทีมมีของตัวเองอยู่แล้วก็เอามาใช้แทนได้

Claude เขียนจาก file และระบบจริงที่คุณเปิดให้ดู เรื่องไหนหาไม่เจอจะใส่ `[TBC]` แล้วถามกลับ ส่วนเรื่องที่ต้องเลือก คุณเป็นคนตัดสินเอง

เลขข้อใน BRD จะตามไปถึง ticket กับ test case ด้วย วันไหนลูกค้าถามว่าข้อนี้มาจากไหน ก็ย้อนไปดูได้ว่าตกลงกันในประชุมครั้งไหน

## ลองสั่งดู

```
/mom ทำ MOM ประชุม PMO ครั้งที่ 5
/brd ทำ BRD ระบบขออนุมัติของลูกค้า X เล่มภาษาไทย
/test เขียน test case จาก spec feature X
```

จำคำสั่งไม่ได้ก็พิมพ์ `/ba` เฉยๆ จะมีตารางขึ้นมาว่าทำอะไรได้บ้าง ต้องพิมพ์ว่าอะไร และใช้ file ไหน แต่ถ้าเปิด folder ของ project ที่ทำค้างอยู่ จะบอกแทนว่างานถึงไหนแล้ว รออะไร และทำอะไรต่อได้

พิมพ์ "check" คือให้รายงานอย่างเดียว อยากให้แก้ file ด้วยต้องพิมพ์ "แก้เลย"

## ไม่ต้องโยน file ใหม่ทุกครั้ง

project หนึ่งใช้ folder เดียว เปิดให้ Claude ครั้งเดียวตอนเริ่ม chat (กด + > Add folder) งานที่ทำเสร็จจะเก็บอยู่ในนั้น พอสั่งงานถัดไป Claude ก็หยิบของเดิมมาใช้ต่อเอง ที่ต้องส่งเพิ่มมีแค่ของใหม่ เช่น transcript กับ slide ของประชุมรอบล่าสุด

## ทำอะไรได้บ้าง

| อยากได้ | พิมพ์ | Skill |
|---|---|---|
| Deck kickoff, requirement, user journey และชุดส่งมอบงาน | `/ba` | `ba-agent` |
| MOM จาก transcript หรือ note พร้อมไล่ follow item รอบก่อนให้ | `/mom` | `ba-mom` |
| BRD จะเขียนใหม่ เพิ่มหัวข้อ หรือให้ช่วยตรวจก็ได้ | `/brd` | `ba-brd-authoring` |
| Test case และ run test บน DEV/UAT แล้วลงผลใน Excel | `/test` | `ba-browser-test` |
| ภาพหน้าจอจากระบบจริง คม 2 เท่า ปิดข้อมูลส่วนตัว และจดตำแหน่งปุ่มไว้ลากเส้นชี้ในคู่มือ | `/capture` | `ba-screen-capture` |
| คู่มือ PowerPoint หรือ Word จะทำใหม่หรือ update เล่มเดิมก็ได้ | `/manual` | `ba-user-manual` |
| Spec จากเอกสารที่กระจายอยู่หลายที่ หรือดูว่า spec เดิมต้องแก้ตรงไหน | บอกเป็นประโยคได้เลย | `feature-spec-compiler` |
| Jira ticket จาก spec, MOM หรือ bug | บอกเป็นประโยคได้เลย | `ba-jira-ticket` |

มี agent ชื่อ `ba-agent` ให้ด้วย ไว้ส่งงานไปทำแยก เช่น "ให้ ba-agent ทำ test case จาก BRD นี้แล้วสรุปกลับมา" ทำเสร็จจะกลับมาบอกว่าได้อะไรบ้าง และมีเรื่องไหนรอคุณตัดสิน chat ไหนส่งงานต่อให้ agent ไม่ได้ก็สั่งผ่าน `/ba` ตามปกติ

## ติดตั้ง

ถ้าเคยลง ba-workspace ชุดอื่นไว้ ให้ปิดหรือลบของเก่าก่อน เพราะชื่อ skill กับคำสั่งซ้ำกัน เปิดพร้อมกันแล้วจะแย่งกันทำงาน

ใน Claude app เปิดหน้า Plugins กด Add > Add marketplace ใส่ `katenapat/ba-workspace` แล้วเพิ่ม `ba-workspace-public`

ถ้าใช้ Claude Code ให้ run 2 บรรทัดนี้ใน Terminal

```bash
claude plugin marketplace add katenapat/ba-workspace
claude plugin install ba-workspace-public@katenapat
```

ถ้ามีคนส่ง file `ba-workspace-public.plugin` มาให้ กดเพิ่มจากใน chat หรือ upload ที่หน้า Plugins ก็ได้

เสร็จแล้วเปิด chat ใหม่ พิมพ์ `/ba` ได้เลย ถ้าใช้บัญชีองค์กรแล้วเพิ่มไม่ได้ ต้องให้ผู้ดูแลเปิดให้ก่อน

Skill กับคำสั่งใช้ได้ทั้งใน chat และ Claude Code ถ้าอยากให้ agent คุมทั้ง session ของ Claude Code ให้เปิดด้วย `claude --agent ba-workspace-public:ba-agent`

## ใส่ชื่อกับ logo ของทีม

Template ทุกตัวเป็นกลาง เว้นช่อง `[Logo]`, `{{Company}}` และ `[Company]` ไว้ให้เติม ทำครั้งเดียวพอ แนบ logo ใน chat แล้วพิมพ์ประมาณนี้

> /ba ใส่ชื่อบริษัท XYZ Company, logo ที่แนบ และสี 0F766E ใน template ทุกตัว แล้วเก็บไว้ใน _templates

จะได้ template ชุดของทีมอยู่ใน `_templates` รอบหน้า Claude ก็เริ่มจากชุดนี้ ส่วนต้นฉบับใน plugin ไม่เปลี่ยน ถ้าทีมมี template ของตัวเองอยู่แล้ว วางไว้ใน `_templates` ได้เลย

Excel ของ test script ไม่มีที่ให้ใส่ชื่อหรือ logo ส่วน MOM ใส่ได้แค่ชื่อบริษัท ช่อง logo ในคู่มือ PowerPoint เว้นไว้ให้ logo ลูกค้า ใส่ตอนทำคู่มือแต่ละเล่ม

Deck กับคู่มือ PowerPoint ใช้ font IBM Plex Sans Thai ส่วน Word ใช้ TH Sarabun New โหลดฟรีทั้งคู่ แต่ไม่ได้ฝังมาใน file เครื่องไหนยังไม่มีให้ลงก่อน ไม่งั้น PowerPoint กับ Word จะหยิบ font อื่นมาใช้แทน แล้วบรรทัดกับเลขหน้าจะเลื่อน

## เริ่ม project ใหม่

สร้าง folder เปล่าของลูกค้ารายนี้ไว้ 1 folder กด + > Add folder ใน Claude app บนเครื่อง แล้วพิมพ์ `/ba เริ่ม project ใหม่ ลูกค้า X` ตอนเปิด folder ต้องกดเอง เพราะ Claude เขียนได้เฉพาะ folder ที่เปิดให้ และอย่าเปิด folder ใหญ่ที่รวมลูกค้าทุกราย

จากนั้น Claude จะจัดข้างในให้แบบนี้ เก็บ file ที่แนบใน chat เข้าที่ แล้วบอกว่าเอกสารแรกยังขาดอะไร

```
ลูกค้า X/
  STATUS.md          ทำอะไรไปแล้ว รออะไร ต่อไปทำอะไร
  sources.md         เรื่องไหนมาจาก file ไหน และมติวันไหน
  open-questions.md  คำถามที่ยังไม่มีคำตอบ และใครต้องตอบ
  01_kickoff/        Feature List กับ Manday, deck kickoff
  02_requirements/   deck requirement, user journey, form และรายการ field ของลูกค้า
  03_brd/            BRD ทุก version และภาพหน้าจอ
  04_mom/            transcript หรือ note, slide ที่ใช้ประชุม, MOM
  05_spec/           spec และร่าง Jira ticket
  06_test/           test script, ผล test และหลักฐาน
  07_manual/         คู่มือและภาพ
```

ขั้นนี้ทำแค่คนแรก คนอื่นในทีมกด + > Add folder เลือก folder เดียวกัน แล้วพิมพ์ "อ่าน STATUS.md แล้วทำต่อ" (ตอนเปิด chat ใหม่ของ project เดิมก็ใช้ประโยคนี้) ตัว folder ต้องอยู่ในที่ที่ทุกคนเปิดได้ และ file หนึ่งควรมีคนแก้คนเดียว

- มี folder เดิมที่จัดไว้อีกแบบก็ใช้ต่อได้ Claude ไม่ย้ายและไม่เปลี่ยนชื่ออะไร แค่เพิ่ม file จดงาน 3 file ด้านบนให้
- Transcript หรือ file ใหม่จะวางใน folder เองหรือแนบใน chat ก็ได้ ถ้าแนบใน chat เดี๋ยว Claude เก็บสำเนาเข้า folder ให้
- อย่าเอา file ของลูกค้ารายอื่น หรือ file ที่มีรหัสผ่านกับข้อมูล login มาไว้ในนี้ เพราะ Claude อ่านได้ทั้ง folder
- ถ้าเปิด folder แบบอ่านอย่างเดียว หรือไม่ได้ใช้ app บนเครื่อง Claude จะเก็บ file ให้ไม่ได้ จะส่งมาใน chat แล้วบอกว่าควรวางไว้ตรงไหน

## สั่งงานแต่ละแบบ

### Kickoff, Requirement และ User Journey

```
/ba ทำ deck kickoff ของลูกค้า X
/ba ทำ deck requirement ครั้งที่ 1 ของลูกค้า X เรื่อง login กับการสร้างคำขอ
/ba ทำ deck user journey กับหน้าจอ ให้ลูกค้า X ยืนยันก่อนทำ BRD
```

ปกติจะทำเรียงกันแบบนี้แล้วต่อด้วย BRD เพราะงานหลังใช้ file ของงานก่อน แต่จะเริ่มจากตัวไหนก็ได้ ถ้ายังไม่มี file ของงานก่อน Claude จะใช้ Feature List, MOM หรือ note ที่มีแทน

| Deck | File หลัก | มีก็ยิ่งดี | ที่เหลือคุณทำต่อ |
|---|---|---|---|
| Kickoff 37 หน้า | Feature List กับ Manday | requirement วันแรกของลูกค้า, deck presale, แผนงานจาก PM | ยืนยัน scope, CR, ทีม และวันที่ ส่วนแผนงาน, warranty กับ SLA ใน template เป็นแค่ตัวอย่าง ต้องถาม PM หรือ Sales |
| Requirement 26 หน้า ใช้ 1 file ต่อประชุม 1 ครั้ง | deck kickoff | MOM หรือ transcript รอบก่อน, form กับรายการ field ของลูกค้า | เลือกคำถามที่จะถามจริง ประชุมเสร็จแล้วสั่ง `/mom` |
| User Journey 9 แบบ ทำซ้ำได้ตามจำนวนหน้าจอ | deck requirement หรือ MOM | link DEV หรือ UAT กับบัญชีทดสอบ, link Figma | ให้ลูกค้าดูและยืนยัน แล้วเก็บความเห็นลง MOM |

Claude เก็บไว้เฉพาะหน้าที่ตรงกับ scope แล้วเติมช่อง `{{...}}` จาก file ที่มี ช่องไหนไม่มีข้อมูลจะเป็น `[TBC]` และไปอยู่ใน `open-questions.md` ด้วย เสร็จแล้วแยกฉบับลูกค้าให้อีก file ที่ไม่มี speaker notes กับ comment

### MOM

`/mom ทำ MOM ประชุม PMO ครั้งที่ 5`

แนบ transcript หรือ note, slide ที่ใช้จริง และ MOM รอบก่อน

ตัวเลขกับสถานะเอาตาม slide ส่วนมติเอาตามที่พูดกันในห้อง

ของค้างจากรอบก่อน (follow item) จะไล่ให้ทีละข้อว่าปิดแล้ว ทำต่อ หรือยกเลิก ใช้เลขข้อเดิมไปตลอด

ถ้ามีแต่ file เสียง ต้องแปลงเป็นข้อความก่อน ใช้ Teams (Recap > Transcript > Download) หรือ Word บน web (Home > Dictate > Transcribe > Upload audio) ก็ได้

### BRD

`/brd ทำ BRD ระบบขออนุมัติของลูกค้า X เล่มภาษาไทย`

ถ้า project นี้มี BRD อยู่แล้ว Claude จะทำต่อจากเล่มนั้น ถ้าไม่มีค่อยเริ่มจาก template ระหว่างอ่านจะจดไว้ว่าเรื่องไหนมาจาก file ไหน เจอสอง file พูดไม่ตรงกันก็ใช้มติล่าสุด แล้วจดไว้ให้คุณดู

จากนั้นจะไล่ว่าแต่ละ role ทำอะไรได้ในแต่ละสถานะ ข้อที่ไม่มี file ไหนตอบก็กลายเป็นคำถาม ในเล่มขึ้นเป็น `[TBC]` ส่วนหน้าจอที่ยังไม่มีภาพจะเป็นกรอบเทาไว้ก่อน ร่างแรกช่องว่างเลยเยอะ ถือว่าปกติ เพราะ template เล่มหนึ่งมีจุดให้เติมหรือเลือก 98 ถึง 186 จุด กับกรอบภาพอีก 28 ถึง 60 ภาพ

เวลาแก้ Claude จะเสนอมาเป็นข้อๆ ว่าเดิมเขียนว่าอะไร จะเปลี่ยนเป็นอะไร คุณบอก "แก้เลย" ถึงจะแก้ file ให้ และได้เป็น version ใหม่ ไม่ทับของเดิม ก่อนส่งลูกค้าให้เปิดใน Word คลิกขวาที่สารบัญแล้วเลือก Update Field หนึ่งรอบ

อย่าเอา BRD ของลูกค้ารายอื่นมาเปลี่ยนชื่อแล้วใช้ต่อ ข้อมูลรายเดิมมักค้างอยู่ในภาพ คำอธิบายภาพ และข้อมูลของ file

### Spec กับ Jira ticket

`ทำ spec feature X จาก BRD` จะได้ file `.md` ใน `05_spec/` เรื่องที่ยังไม่มีคำตอบไปรวมอยู่ใน Open Questions พร้อมบอกว่าใครต้องตอบ ถ้ามี spec เดิมอยู่แล้ว Claude จะเสนอเฉพาะจุดที่ต้องแก้

`แตก ticket จาก MOM นี้` Claude จะเสนอก่อนว่าแตกได้กี่ใบ แล้วร่างให้อ่าน ต้องรอคุณยืนยันถึงจะสร้างใน Jira ครั้งแรกจะถามว่าลง project ไหน แล้วจดไว้ใน `sources.md` รอบหน้าไม่ต้องบอกซ้ำ

### Test

แยกสั่งเป็น 2 รอบ ให้เขียน case ก่อน แล้วค่อยให้ run

```
/test เขียน test case จาก spec feature X
/test run TS01 ถึง TS03 บน UAT แล้วลงผลใน Excel
```

Expected Result มาจาก spec, BRD หรือ ticket ไม่ได้ดูจากหน้าจอ ถ้า run แล้วระบบไม่ตรงกับที่คาดไว้ Claude จะลงผลตามที่เห็น แล้วร่างแจ้ง bug ไว้ให้คุณดูว่าเป็น bug จริงหรือ spec เขียนผิด แต่ละรอบลงผลใน Excel สำเนา เล่มหลักไม่เปลี่ยน

### คู่มือ

`/manual ทำคู่มือผู้ใช้ของระบบ X`

Claude จะเข้าไปดูใน DEV หรือ UAT ก่อนว่าระบบมี menu กับ feature อะไร เรื่องที่ดูจากหน้าจอแล้วไม่รู้ จะรวมมาถามทีเดียว

พอเลือก template และตัดบทที่ระบบไม่มีออกแล้ว จะได้รายการภาพใน `07_manual/manifest.xlsx` ช่อง `note` บอกว่าภาพไหนคุณต้องส่งให้เอง เช่น email กับหน้า login จากนั้นคุณ login ให้ แล้ว Claude จะไล่ capture ตามรายการ วางภาพ ลากเส้นชี้ปุ่ม ใส่คำอธิบาย, logo, link และเลขหน้า ตรวจครบทุกหน้าแล้วถึงส่ง file กับ PDF พร้อมเรื่องที่ต้องให้คุณยืนยัน

ภาพใน template PowerPoint เป็นหน้าจอวาดของระบบขออนุมัติที่สมมติขึ้นมา มีไว้ให้รู้ว่าตรงไหนควรเป็นภาพอะไร ต้องเปลี่ยนเป็นภาพจริงทุกภาพก่อนส่ง อยากแก้คำเองก็แก้ใน `manifest.xlsx` กับ `texts.xlsx` แล้วบอกให้ประกอบเล่มใหม่

## Template อยู่ตรงไหน

| เอกสาร | File |
|---|---|
| Kickoff | `skills/ba-agent/assets/Kickoff_Template.pptx` |
| Requirement | `skills/ba-agent/assets/Requirement_Gathering_Template.pptx` |
| User Journey และหน้าจอ | `skills/ba-agent/assets/User_Journey_UI_Template.pptx` |
| MOM | `skills/ba-mom/assets/MOM_Template.docx` |
| BRD ระบบ web ที่มี portal กับ Back Office (อังกฤษ) | `skills/ba-brd-authoring/assets/BRD_Web_System_Template_EN.docx` |
| BRD ระบบขออนุมัติ (ไทย) | `skills/ba-brd-authoring/assets/BRD_Approval_Workflow_Template_TH.docx` |
| BRD ระบบที่เชื่อมต่อกับระบบอื่น (ไทย) | `skills/ba-brd-authoring/assets/BRD_System_Integration_Template_TH.docx` |
| Feature spec | `skills/feature-spec-compiler/assets/spec-template.md` |
| Jira ticket | `skills/ba-jira-ticket/references/template-*.md` |
| Test script และผล test | `skills/ba-browser-test/assets/Test_Script_Template.xlsx` |
| คู่มือผู้ใช้ และคู่มือ Admin (PowerPoint, อังกฤษ) | `skills/ba-user-manual/assets/User_Guide_Template.pptx`, `Admin_Guide_Template.pptx` |
| คู่มือแบบอธิบายทีละ field 5 เล่ม (Word, ไทย) | `skills/ba-user-manual/assets/UserManual_*_Template_TH.docx` |
| ส่งมอบงาน | ตารางใน `skills/ba-agent/references/decks.md` |

Deck presale ไม่มีให้ เพราะเนื้อหาขึ้นกับบริการของแต่ละทีม ใช้ deck ล่าสุดของทีมได้เลย

ถ้าได้มาเป็น file `ba-workspace-public.plugin` แล้วอยากเปิดดูข้างใน ให้เปลี่ยนนามสกุลเป็น `.zip` แล้ว unzip

## ถ้า product มี spec หรือ KB อยู่แล้ว

ตอนเริ่ม project บอก Claude ครั้งเดียวว่าอยู่ที่ไหน จะเป็น repo, Notion, Confluence หรือ folder ในเครื่องก็ได้ Claude จดไว้ใน `sources.md` แล้วไปอ่านจากที่นั่นให้ทุกงาน

อะไรที่มีใน spec หรือ KB ถือว่าเป็นมาตรฐานของ product ไม่ต้องถามลูกค้าซ้ำ อะไรที่ไม่มีถือว่าทำให้ลูกค้ารายนี้รายเดียว Claude อ่านอย่างเดียว ไม่เข้าไปแก้ ถ้าเจอจุดผิดหรือมีคำถามจะจดใน `open-questions.md` ติดป้าย `KB` ไว้ให้คุณส่งต่อเจ้าของ

ไม่มีทั้งสองอย่างก็ใช้งานได้ แค่ `[TBC]` อาจจะเยอะหน่อย

## ต้องเชื่อมอะไรบ้าง

MOM, BRD และ deck ไม่ต้องเชื่อมอะไร แนบ file หรือเปิด folder ก็พอ ส่วน Atlassian (Jira), Notion และ Figma ค่อยเชื่อมตอนที่ต้องใช้ บัญชีใครบัญชีมัน เห็นได้เท่าที่ตัวเองมีสิทธิ์

ถ้าจะ capture หรือ test web ภายใน ต้องเปิด Claude app บนเครื่องทิ้งไว้ เพราะใช้ browser ในนั้น ถ้าภาพหรือ case เยอะมาก ให้ใช้ Playwright แทน แล้ว run จาก Terminal หรือ Claude Code บนเครื่องตัวเอง (`pip install playwright`)

Plugin นี้ใช้ skill `docx`, `pptx` และ `xlsx` ร่วมด้วย มีใน Claude อยู่แล้ว ส่วน `humanizer` มีก็ดี ไม่มีก็ได้

## ความปลอดภัย

- คุณ login เองทุกครั้ง Claude ไม่พิมพ์และไม่เก็บรหัสผ่าน, PIN หรือ OTP และไม่เก็บ session ไว้ใช้รอบหน้า ใช้เสร็จแล้วกด Log out เองด้วย
- พอคุณเลือก case แล้ว Claude จะเปิดดู ส่ง อนุมัติ ปฏิเสธ หรือยกเลิกรายการทดสอบให้ได้ แต่ต้องเป็นบัญชีทดสอบบน DEV/UAT เท่านั้น ห้ามทำบน production ห้ามใช้กับข้อมูลจริงของลูกค้า และห้ามจ่ายเงินจริง
- Browser ของ Claude app กับ Chrome ไม่มีตัวกัน production ต้องดู URL ก่อนเริ่มทุกครั้ง ถ้าใช้ script Playwright หน้าที่ไม่ใช่ DEV/UAT จะปิดเองหลัง login
- Claude ต้องขอยืนยันก่อนทุกครั้งที่จะส่ง email, เขียนลง Jira หรือ Notion, share, ลบ หรือเขียนทับ file
- ข้อมูลของลูกค้าแต่ละรายไม่เอามาปนกัน และไม่ใส่ข้อมูลลูกค้าใน template หรือใน plugin
- เอกสารยึดตาม file ของ project ไม่เอา memory ของบัญชีมาเป็นข้อมูล ถ้าสองอย่างนี้ไม่ตรงกันให้ใช้ตาม file
- ก่อนส่ง file ให้ลูกค้า Claude จะใช้ `check_copy.py` หาชื่อคน, email, เลขบัตร, comment, speaker notes, ช่องที่ยังไม่ได้เติม แล้วก็ slide กับ sheet ที่ซ่อนอยู่ แต่ตัวตรวจอ่านได้แค่ข้อความ ภาพทุกภาพยังต้องดูด้วยตา

## ถ้าอยากแก้ plugin เอง

`house-rules.md` อยู่ใน `references` ของทั้ง 8 skill และต้องเหมือนกันทุกที่ แก้ที่หนึ่งแล้วคัดลอกไปให้ครบ script ที่ใช้ร่วมกันก็แบบเดียวกัน (`book.py`, `check_copy.py`, `fonts.py`, `ba_browser.py`)

อย่าใส่ชื่อ, logo หรือภาพหน้าจอของลูกค้าลงใน template ของ plugin เก็บไว้ใน `_templates` ของทีมหรือ folder ของ project แทน

## License

MIT เอาไปใช้ แก้ หรือแจกต่อได้ ขอแค่แนบ file `LICENSE` ไปด้วย ส่วน icon ใน template PowerPoint เป็นของ Lucide ซึ่งมี license ของเขาเอง ดูได้ใน `THIRD_PARTY_NOTICES.txt`
