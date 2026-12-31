# Jira mapping

ค่าคงที่สำหรับยิงผ่าน Atlassian MCP ของแต่ละทีมไม่เหมือนกัน ไฟล์นี้จึงบอกแค่ว่าต้องรู้อะไรบ้างและหาได้จากไหน

**ค่าจริงจดไว้ใน `sources.md` ของโปรเจกต์ หัวข้อ `## Jira`** ดึงครั้งเดียวแล้วใช้ต่อ อย่าถาม user ซ้ำทุกครั้ง ยังไม่มีหัวข้อนี้ให้ดึงค่าตาม "วิธีเติมค่า" แล้วเพิ่มให้ ตามแบบนี้

```markdown
## Jira
- cloudId: <จาก getAccessibleAtlassianResources>
- site: https://<ชื่อทีม>.atlassian.net
- ตรวจล่าสุด: <วันที่>

| ชื่อที่ user เรียก | projectKey | ชื่อใน Jira | issue type ที่มี | field บังคับเพิ่ม | หมายเหตุ |
|---|---|---|---|---|---|
| <ชื่อบอร์ด> | <KEY> | <ชื่อเต็ม> | Epic / Story / Task / Bug | ไม่มี | |
```

## Issue type map

taxonomy ที่ใช้คุยกัน → `issueTypeName` จริงในโปรเจกต์ (ต้องตรงตัวอักษร)

| ที่คุยกัน | issueTypeName | หมายเหตุ |
|---|---|---|
| Feature / Product change | `Story` | ติด tag `[FE]` / `[BE]` ตามทีม · สองฝั่งแตกสองใบผูก `Relates` |
| งานย่อยที่แตกจาก feature | `Story` | ไม่ใช้ type `Task` |
| Bug | `Bug` | แยกใบตามทีม FE / BE · ระบุทีมใน Task Description |
| Refactor / technical maintenance | `Story` | ติด tag `[FE]` / `[BE]` |
| Epic / งานร่ม | — | skill ไม่สร้างและไม่ผูก BA จัดการเอง |

โปรเจกต์ที่ไม่มี type `Story` หรือ `Bug` ให้ถาม BA ว่าใช้ type ไหนแทน แล้วจดไว้ในหัวข้อเดียวกัน

## Required fields ต่อ type

บาง project บังคับ field ที่ไม่ได้อยู่ใน parameter หลัก ต้องส่งผ่าน `additional_fields` ดูจาก `getJiraIssueTypeMetaWithFields` ส่วน Reporter ที่ขึ้นว่าบังคับ ปกติ Jira ใส่ชื่อคนสร้างให้เอง

ถ้า Jira ตอบว่าขาด field แปลว่ามีคนเปลี่ยนการตั้งค่า ให้ดึงใหม่ตาม "วิธีเติมค่า"

## Label convention

| label | ใช้เมื่อ |
|---|---|
| `ba-draft` | ticket ที่ยังมี Open Question ค้าง |
| `Ticket-ref:xxxxxx` (xxxxxx = เลข Support Ticket ที่ผู้แจ้งให้มา — ใช้ hyphen เพราะ Jira label ห้ามมีเว้นวรรค) | bug ที่มี Support Ticket อ้างอิง — ใส่เป็น label เพิ่มจาก label อื่น ไม่ใช่แทนที่ |

## วิธีเติมค่า

1. `getAccessibleAtlassianResources` → ได้ `cloudId` กับ site URL
2. ถาม user ว่าโปรเจกต์ไหน → `getVisibleJiraProjects` เพื่อยืนยัน key
3. `getJiraProjectIssueTypesMetadata` ด้วย projectKey นั้น → รายชื่อ issue type จริง
4. `getJiraIssueTypeMetaWithFields` ต่อ type ที่จะใช้ → ดูว่า field ไหน required
5. จดลงหัวข้อ `## Jira` ใน `sources.md` พร้อมวันที่ งานถัดไปอ่านจากตรงนั้น

## กฎ

- `issueTypeName` ห้ามเดา ถ้าไม่ตรงกับที่มีในโปรเจกต์ Jira จะ reject ทั้งใบ
- ถ้ามีหลายโปรเจกต์ ให้ถามว่าใบนี้ลงโปรเจกต์ไหนก่อนสร้าง อย่าใช้ค่า default จากใบก่อนหน้า
- Bug / Story ที่แตกมาจาก Improvement ของอีเมลตอบ Support Ticket ให้ถามยืนยันบอร์ดทุกครั้งก่อนสร้าง แม้บทสนทนาเดียวกันเคยใช้บอร์ดอื่นมาก่อน
- ห้ามเก็บ API token, password, หรือ credential ใด ๆ ทั้งในไฟล์นี้และใน `sources.md` — MCP ใช้ OAuth ของ user อยู่แล้ว
