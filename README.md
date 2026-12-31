# ba-workspace-public 1.0.2

BA agent กับ skill สำหรับงานเอกสารของ project ตั้งแต่ kickoff, MOM, BRD, spec, Jira, test script, UAT ไปจนถึงคู่มือ พร้อม template เปล่าของเอกสารแต่ละแบบ

ทุกงานใช้หลักเดียวกัน คือยึดเอกสารต้นทาง ไม่เดา ให้ BA เป็นคนตัดสิน และส่งต่อเลข ID จากเอกสารหนึ่งไปอีกเอกสารหนึ่ง

## หลักคิด: ไม่ต้องโยน file เข้าไปทุกครั้ง

- **ของกลาง ใช้ร่วมกันทุกลูกค้า:** template อยู่ใน plugin หรือใน folder `_templates` ของ team
- **ของลูกค้าแต่ละราย:** 1 project ใช้ 1 folder เปิดให้ครั้งเดียวต่อ chat (กด + > Add folder) เอกสารที่ทำเสร็จเก็บไว้ที่นี่ งานถัดไป Claude หยิบไปใช้ต่อเอง
- **ที่ BA ต้องเติม:** เฉพาะของใหม่ เช่น transcript กับ slide ของประชุมครั้งล่าสุด

## มีอะไรบ้าง

| ส่วน | ชื่อ | ใช้ทำอะไร |
|---|---|---|
| Skill | `ba-agent` | ทำงานเป็น BA ตลอด project ทำ deck kickoff, deck requirement, deck user journey และชุดส่งมอบ |
| Skill | `ba-mom` | MOM จาก transcript หรือ note เทียบกับ slide และไล่ follow item |
| Skill | `ba-brd-authoring` | เขียน เพิ่ม และตรวจ BRD |
| Skill | `feature-spec-compiler` | รวมเอกสารเป็น spec หรือหาว่าต้องแก้ spec เดิมตรงไหน |
| Skill | `ba-jira-ticket` | แตก spec, MOM หรือ bug เป็น Jira ticket |
| Skill | `ba-browser-test` | เขียน test case และ run test บน DEV/UAT พร้อมบันทึกผล |
| Skill | `ba-screen-capture` | capture หน้าจอระบบจริงแบบคมชัด 2 เท่า ปิดข้อมูลส่วนตัว และจดตำแหน่งปุ่มไว้ทำเส้นชี้ |
| Skill | `ba-user-manual` | ทำและ update คู่มือ (PowerPoint หรือ Word) |
| Agent | `ba-agent` | BA ที่รับงานไปทำแยก แล้วรายงานกลับพร้อมเรื่องที่ต้องให้ BA ตัดสิน |
| คำสั่ง | `/ba` `/mom` `/brd` `/test` `/capture` `/manual` | เรียกงานแต่ละแบบตรงๆ |

## ติดตั้ง

1. ถ้าเคยติดตั้ง ba-workspace ชุดอื่นไว้ ให้ปิดหรือลบก่อน ชื่อ skill กับคำสั่งซ้ำกัน เปิดพร้อมกันแล้วจะแย่งกันทำงาน
2. เลือกวิธีที่สะดวก ถ้าเป็นบัญชีองค์กร ผู้ดูแลอาจต้องเปิดให้ก่อน
   - **Claude app:** หน้า Plugins กด Add > Add marketplace ใส่ `katenapat/ba-workspace` แล้วเพิ่ม `ba-workspace-public`
   - **Claude Code:** `claude plugin marketplace add katenapat/ba-workspace` แล้ว `claude plugin install ba-workspace-public@katenapat`
   - **มี file `ba-workspace-public.plugin`:** กดเพิ่มใน chat หรือ upload ในหน้า Plugins
3. เปิด chat ใหม่ แล้วพิมพ์ `/ba`

skill กับคำสั่งใช้ได้ทั้งใน chat และ Claude Code ส่วน agent ใช้ได้ในงานที่ส่งต่อให้ agent ได้ และใน Claude Code (`claude --agent ba-workspace-public:ba-agent`)

## ใส่หน้าตาของ team (ทำครั้งเดียว)

template ทุกตัวเป็นกลาง ไม่มีชื่อบริษัทและไม่มี logo ที่ว่างไว้ให้เติมคือช่อง `[Logo]`, `{{Company}}` และ `[Company]`

แนบ logo ใน chat แล้วพิมพ์ เช่น

> /ba ใส่ชื่อบริษัท XYZ Company, logo ที่แนบ และสี 0F766E ใน template ทุกตัว แล้วเก็บไว้ใน _templates

- ได้สำเนาใน `_templates` ตัวต้นฉบับใน plugin ไม่เปลี่ยน งานหลังจากนี้ Claude เริ่มจากชุดของ team
- ใช้ได้กับ PowerPoint และ Word ส่วน Excel ของ test script ไม่มี brand ให้ใส่
- ช่อง logo ในคู่มือ PowerPoint เป็นของลูกค้า ใส่ตอนทำคู่มือแต่ละเล่ม ส่วน MOM มีแค่ชื่อบริษัท ไม่มีช่อง logo
- team ที่มี template ของตัวเองอยู่แล้ว วางใน `_templates` ได้เลย

**Font:** deck กับคู่มือ PowerPoint ใช้ IBM Plex Sans Thai ส่วน Word ใช้ TH Sarabun New ทั้งสองตัวโหลดฟรี ไม่ได้ฝังมาใน template เครื่องที่ยังไม่มีให้ลงก่อน ไม่งั้น PowerPoint กับ Word จะใช้ font อื่นแทน แล้วบรรทัดกับเลขหน้าจะเลื่อน

## เริ่มใช้

- ไม่แน่ใจว่าเริ่มยังไง พิมพ์ `/ba` เฉยๆ จะบอกว่าทำเอกสารอะไรได้บ้าง พิมพ์ว่าอะไร และใช้ file ไหน ถ้าเปิด folder ของ project ที่ทำอยู่ จะบอกสถานะกับงานถัดไปแทน
- project ใหม่ พิมพ์ `/ba เริ่ม project ใหม่ ลูกค้า X`
- เปิด chat ใหม่ของ project เดิม ให้เริ่มด้วย "อ่าน STATUS.md แล้วทำต่อ"
- อยากให้ agent ไปทำแยก ให้บอกว่า "ให้ ba-agent ทำ test case จาก BRD นี้แล้วสรุปกลับมา"
- "check" แปลว่ารายงานอย่างเดียว ถ้าให้แก้ file ให้บอกว่า "แก้เลย"

## เริ่ม project ใหม่: Claude จัด folder ให้

ทำครั้งเดียวต่อ project คนแรกทำ คนอื่นใช้ folder เดียวกัน

1. **เปิด folder ให้ Claude:** BA สร้าง folder เปล่าของลูกค้ารายนี้ 1 folder แล้วกด + > Add folder ใน Claude app บนเครื่อง ขั้นนี้ BA ต้องทำเอง เพราะ Claude เขียนได้เฉพาะ folder ที่เปิดให้ อย่าเปิด folder ใหญ่ที่รวมลูกค้าทุกราย
2. **สั่ง:** พิมพ์ `/ba เริ่ม project ใหม่ ลูกค้า X`
3. **จัดข้างใน:** Claude สร้าง folder ย่อย 7 folder กับ file จด 3 file เก็บ file ที่แนบใน chat เข้าที่ให้ แล้วบอกว่าเอกสารแรกยังขาดอะไร
4. **คนอื่นใน team:** กด + > Add folder เลือก folder เดียวกัน แล้วพิมพ์ "อ่าน STATUS.md แล้วทำต่อ" ตัว folder ต้องอยู่ในที่ที่ทุกคนเปิดได้ และให้แต่ละ file มีเจ้าของคนเดียว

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

- **มี folder เดิมที่จัดไว้แบบอื่น:** ใช้ต่อได้เลย Claude ไม่ย้าย file และไม่เปลี่ยนชื่อ แค่เพิ่ม file จดให้ 3 file
- **File ใหม่ เช่น transcript:** วางใน folder หรือแนบใน chat ก็ได้ ถ้าแนบใน chat เดี๋ยว Claude เก็บสำเนาเข้า folder ให้
- **ต้องไม่มี:** file ของลูกค้ารายอื่น และ file ที่เก็บรหัสหรือ login เพราะ Claude อ่านได้ทั้ง folder
- **เปิดแบบอ่านอย่างเดียว หรือไม่ได้ใช้ app บนเครื่อง:** Claude เก็บ file ให้ไม่ได้ จะส่งใน chat แล้วบอกว่าควรวางไว้ตรงไหน

## สั่งงานแต่ละแบบ

### Kickoff, Requirement และ User Journey

- `/ba ทำ deck kickoff ของลูกค้า X`
- `/ba ทำ deck requirement ครั้งที่ 1 ของลูกค้า X เรื่อง login กับการสร้างคำขอ`
- `/ba ทำ deck user journey กับหน้าจอ ให้ลูกค้า X ยืนยันก่อนทำ BRD`

งานหลังใช้ file ของงานก่อน คือ Kickoff > Requirement > User Journey > BRD แต่เริ่มจากตัวไหนก็ได้ ถ้าไม่มี file ของงานก่อน Claude จะใช้ Feature List, MOM หรือ note ที่มีแทน

| Deck | File หลัก | มีก็ยิ่งดี | BA ทำต่อ |
|---|---|---|---|
| Kickoff (37 หน้า) | Feature List กับ Manday | requirement วันแรกของลูกค้า, deck presale, แผนงานจาก PM | ยืนยัน scope, CR, team และวันที่ แผนงาน, warranty กับ SLA ใน template เป็นแค่ตัวอย่าง ต้องถาม PM หรือ Sales |
| Requirement (26 หน้า, 1 file ต่อการประชุม 1 ครั้ง) | deck kickoff | MOM หรือ transcript ครั้งก่อน, form และรายการ field ของลูกค้า | เลือกคำถามที่จะถามจริง ประชุม แล้วสั่ง `/mom` |
| User Journey (9 แบบ เอาไปทำซ้ำตามจำนวนหน้าจอ) | deck requirement หรือ MOM | link DEV หรือ UAT กับบัญชีทดสอบ, link Figma | ให้ลูกค้าดูและยืนยัน แล้วเก็บความเห็นลง MOM |

Claude เลือกเฉพาะหน้าที่ตรงกับ scope ลบหน้าที่ไม่ใช้ แล้วเติมช่อง `{{...}}` จาก file ที่มี เรื่องที่ไม่มี file ไหนบอกจะใส่ `[TBC]` และลง `open-questions.md` เสร็จแล้วทำฉบับลูกค้าแยกอีก file ไม่มี speaker notes กับ comment

### MOM

`/mom ทำ MOM ประชุม PMO ครั้งที่ 5` แนบ transcript หรือ note, slide ที่ใช้จริง และ MOM ครั้งก่อน

- ตัวเลขกับสถานะยึดตาม slide ส่วนมติยึดตามที่พูดในห้อง
- follow item เดิมไล่ทีละข้อว่าปิดแล้ว ทำต่อ หรือยกเลิก เลขข้อไม่เปลี่ยน
- มีแค่ file เสียง ให้แปลงเป็นข้อความก่อนด้วย Teams (Recap > Transcript > Download) หรือ Word บน web (Home > Dictate > Transcribe > Upload audio)

### BRD

`/brd ทำ BRD ระบบขออนุมัติของลูกค้า X เล่มภาษาไทย`

1. **เลือกเล่มตั้งต้น:** ถ้า project นี้มี BRD อยู่แล้ว Claude ทำต่อจากเล่มนั้น ไม่มีค่อยเริ่มจาก template
2. **อ่านและเทียบ file:** จดว่าเรื่องไหนมาจาก file ไหน ถ้าสอง file บอกไม่ตรงกัน จะใช้มติล่าสุดแล้วจดไว้ให้ BA ดู
3. **หาเรื่องที่ยังไม่มีคำตอบ:** ไล่ว่าแต่ละ role ทำอะไรได้ในแต่ละสถานะ ข้อที่ไม่มี file ไหนบอกกลายเป็นคำถาม
4. **ร่าง:** เรื่องที่ไม่มีใครบอกใส่ `[TBC]` ช่องที่ยังไม่มีภาพเป็นกรอบเทา
5. **แก้:** Claude เสนอเป็นข้อๆ ว่าข้อความเดิมคืออะไร จะเปลี่ยนเป็นอะไร แก้ file เมื่อ BA บอก "แก้เลย" และได้เป็น version ใหม่ ไม่ทับ file เดิม
6. **ส่งลูกค้า:** BA เปิดใน Word คลิกขวาที่สารบัญ เลือก Update Field แล้วส่งเอง

ร่างแรกมีช่องว่างเยอะเป็นปกติ template แต่ละเล่มมีข้อความให้เติมหรือเลือก 98 ถึง 186 จุด และกรอบภาพ 28 ถึง 60 ภาพ อย่าเอา BRD ของลูกค้ารายอื่นมาเปลี่ยนชื่อแล้วใช้ต่อ เพราะข้อมูลของรายเดิมมักค้างอยู่ในภาพ คำอธิบายภาพ และข้อมูลของ file

### Spec และ Jira ticket

- `ทำ spec feature X จาก BRD` ได้ file `.md` ใน `05_spec/` เรื่องที่ไม่มีใครบอกเป็น Open Questions พร้อมคนตอบ ถ้ามี spec เดิมอยู่แล้ว จะเสนอเฉพาะจุดที่ต้องแก้
- `แตก ticket จาก MOM นี้` Claude เสนอว่าจะแตกเป็นกี่ใบก่อน แล้วร่างให้อ่าน สร้างใน Jira เมื่อ BA ยืนยันเท่านั้น ครั้งแรกจะถามว่าลงที่ project ไหนใน Jira แล้วจดค่าที่ต้องใช้ไว้ใน `sources.md` ครั้งต่อไปไม่ถามซ้ำ

### Test

สั่ง 2 ครั้ง ครั้งแรกให้เขียน case ครั้งที่สองให้ run

- `/test เขียน test case จาก spec feature X`
- `/test run TS01 ถึง TS03 บน UAT แล้วลงผลใน Excel`

Expected Result มาจาก spec, BRD หรือ ticket ไม่ได้มาจากหน้าจอ ตอน run ถ้าระบบไม่ตรงกับที่คาดหวัง Claude ลงตามที่เห็นแล้วร่างแจ้ง bug ไว้ให้ BA ดูว่าเป็น bug จริงหรือ spec เขียนผิด Excel ของแต่ละรอบเป็นสำเนา เล่มหลักไม่ถูกแก้

### คู่มือ

`/manual ทำคู่มือผู้ใช้ของระบบ X`

1. Claude เข้า DEV หรือ UAT ดูก่อนว่าระบบมี menu และ feature อะไร เรื่องที่หน้าจอบอกไม่ได้รวมเป็นรายการเดียวให้ BA ตอบ
2. เลือก template ตัดบทที่ระบบไม่มี แล้วทำรายการภาพ `07_manual/manifest.xlsx` ช่อง `note` บอกว่าภาพไหน BA ต้องส่งเอง เช่น email กับหน้า login
3. BA login เอง Claude เปิดหน้าตามรายการแล้ว capture
4. วางภาพตามเลข ลากเส้นชี้ปุ่ม ใส่คำอธิบาย, logo, link และเลขหน้า
5. ตรวจทุกหน้า แล้วส่ง file กับ PDF พร้อมเรื่องที่ BA ต้องยืนยัน

ภาพใน template PowerPoint เป็นหน้าจอวาดของระบบขออนุมัติสมมติ ใช้ดูว่าควรมีภาพอะไรตรงไหน ต้องเปลี่ยนเป็นภาพจริงทุกภาพก่อนส่ง BA แก้คำเองได้ใน `manifest.xlsx` กับ `texts.xlsx` แล้วบอกให้ประกอบเล่มใหม่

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

deck presale ไม่มีให้ เพราะเนื้อหาขึ้นกับบริการของแต่ละ team ใช้ deck ล่าสุดของ team ได้เลย

อยากเปิดดู file เอง ให้เปลี่ยนนามสกุล `ba-workspace-public.plugin` เป็น `.zip` แล้ว unzip

## ถ้า product มี spec หรือ KB ของตัวเอง

ครั้งแรกของ project บอก Claude ว่าอยู่ที่ไหน จะเป็น repo, Notion, Confluence หรือ folder ในเครื่องก็ได้ Claude จดไว้ใน `sources.md` แล้วอ่านจากที่นั่นทุกงาน

- เรื่องที่ spec หรือ KB มี ถือเป็นมาตรฐานของ product ไม่ต้องถามลูกค้าซ้ำ เรื่องที่ไม่มีถือว่าทำให้ลูกค้ารายเดียว
- Claude อ่านอย่างเดียว เจอจุดผิดหรือมีคำถาม จะจดใน `open-questions.md` ติดป้าย `KB` ให้ส่งต่อเจ้าของ

ไม่มี spec หรือ KB ก็ทำงานได้ เรื่องที่ไม่มีเอกสารไหนบอกจะเป็น `[TBC]`

## ต้องเชื่อมอะไรบ้าง

- ตามงานที่ทำ: Atlassian (Jira), Notion, Figma แต่ละคนเชื่อมด้วยบัญชีของตัวเอง เห็นเท่าที่มีสิทธิ์
- MOM, BRD และ deck ไม่ต้องเชื่อมอะไร แนบ file หรือเปิด folder ก็พอ
- การ capture และ test web ภายใน ใช้ browser ใน Claude app จึงต้องเปิด app ที่เครื่องไว้
- ถ้า capture หรือ test จำนวนมาก ใช้ Playwright แล้ว run จาก Terminal หรือ Claude Code ที่เครื่องของ BA (`pip install playwright`)
- skill ที่ใช้ร่วม: `docx`, `pptx`, `xlsx` มีใน Claude อยู่แล้ว ส่วน `humanizer` เป็นตัวเสริม

## ความปลอดภัย

- BA login เองทุกครั้ง Claude ไม่พิมพ์และไม่เก็บรหัสผ่าน, PIN หรือ OTP และไม่เก็บ session ไว้ใช้รอบหน้า ใช้เสร็จแล้ว BA กด Log out เอง
- บน DEV/UAT Claude เปิดดู, ส่ง, อนุมัติ, ปฏิเสธ และยกเลิกรายการทดสอบด้วยบัญชีทดสอบได้ เมื่อ BA เลือก case แล้ว ห้ามทำบน production, กับข้อมูลจริงของลูกค้า หรือจ่ายเงินจริง
- **ข้อจำกัด:** browser ของ Claude app กับ Chrome ไม่มีตัวกัน production ต้องดู URL ก่อนเริ่มทุกครั้ง ส่วน script Playwright ปิดหน้าที่ไม่ใช่ DEV/UAT ให้เองหลัง login
- การส่ง email, เขียน Jira หรือ Notion, share, ลบ หรือเขียนทับ file ต้องยืนยันก่อนทุกครั้ง
- ข้อมูลของลูกค้าแต่ละรายไม่ปนกัน และไม่ใส่ข้อมูลลูกค้าใน template หรือใน plugin
- memory ของบัญชีไม่ใช้เป็นข้อมูลในเอกสาร ถ้าไม่ตรงกับ file ของ project ให้ใช้ตาม file
- ก่อนส่ง file ให้ลูกค้า Claude ใช้ `check_copy.py` หาชื่อคน, email, เลขบัตร, comment, speaker notes, ช่องที่ยังไม่ได้เติม และ slide กับ sheet ที่ซ่อนอยู่ ตัวตรวจอ่านได้แต่ข้อความ จึงต้องดูภาพทุกภาพด้วยตา

## ถ้าจะแก้ plugin เอง

- `house-rules.md` อยู่ใน `references` ของทุก skill เนื้อหาเหมือนกันหมด แก้แล้วต้องแก้ให้เหมือนกันทั้ง 8 ที่
- script ที่หลาย skill ใช้ร่วมกันก็เหมือนกัน (`book.py`, `check_copy.py`, `fonts.py`, `ba_browser.py`) แก้ที่หนึ่งแล้วคัดลอกไปให้ครบ
- อย่าใส่ชื่อ, logo หรือภาพหน้าจอของลูกค้าลงใน template ของ plugin ให้ใส่ใน `_templates` ของ team หรือใน folder ของ project แทน

## License

MIT เอาไปใช้ แก้ และแจกต่อได้ ขอให้แนบ file `LICENSE` ไปด้วย ส่วน icon ใน template PowerPoint มาจาก Lucide ใช้ license ของเขาเอง รายละเอียดอยู่ใน `THIRD_PARTY_NOTICES.txt`
