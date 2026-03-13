# Requirements: Excel VLOOKUP/XLOOKUP Feature

## Overview
ฟีเจอร์สำหรับค้นหาและดึงข้อมูลจากไฟล์ Excel หนึ่งไปหาในอีกไฟล์หนึ่ง คล้ายกับฟังก์ชัน VLOOKUP/XLOOKUP ใน Excel แต่ทำงานกับไฟล์ Excel หลายไฟล์พร้อมกัน

## Business Requirements

### BR-1: Lookup Data Between Excel Files
**As a** user  
**I want to** ค้นหาข้อมูลจากไฟล์ Excel หนึ่ง (lookup table) และนำมาเติมในอีกไฟล์หนึ่ง (main file)  
**So that** ฉันสามารถเชื่อมโยงข้อมูลจากหลายไฟล์โดยอัตโนมัติ โดยไม่ต้องทำ manual lookup

**Acceptance Criteria:**
- ระบุไฟล์หลัก (main file) ที่ต้องการเติมข้อมูล
- ระบุไฟล์อ้างอิง (lookup table file) ที่มีข้อมูลต้นทาง
- เลือก lookup key column จากทั้งสองไฟล์
- เลือก columns ที่ต้องการดึงมาจาก lookup table
- ระบบทำการ lookup และเติมข้อมูลลงในไฟล์หลัก

### BR-2: Multiple Column Lookup
**As a** user  
**I want to** ดึงหลาย columns พร้อมกันจาก lookup table  
**So that** ฉันสามารถเติมข้อมูลหลายฟิลด์ในคครั้งเดียว

**Acceptance Criteria:**
- เลือกได้หลาย columns จาก lookup table
- แต่ละ column ที่เลือกจะถูกเพิ่มเป็น column ใหม่ในไฟล์หลัก
- ชื่อ column ใหม่สามารถกำหนดเองได้ หรือใช้ชื่อเดิมจาก lookup table

### BR-3: Handle Missing Data
**As a** user  
**I want to** กำหนดค่าเริ่มต้นสำหรับกรณีที่ไม่เจอข้อมูล  
**So that** ฉันสามารถควบคุมได้ว่าจะแสดงอะไรเมื่อ lookup ไม่เจอ

**Acceptance Criteria:**
- กรณีไม่เจอข้อมูล สามารถเลือกได้ว่าจะ:
  - ใส่ค่าว่าง (null/NaN)
  - ใส่ค่าเริ่มต้นที่กำหนด (เช่น "N/A", "Not Found", 0)
  - เก็บค่าเดิมไว้ (ถ้ามี column อยู่แล้ว)
- แสดงสถิติว่ามีกี่แถวที่ lookup ไม่เจอ

### BR-4: Multiple Lookup Keys (Composite Key)
**As a** user  
**I want to** ใช้หลาย columns เป็น lookup key พร้อมกัน  
**So that** ฉันสามารถทำ lookup ที่ซับซ้อนขึ้น เช่น ค้นหาจาก (รหัสสาขา + รหัสพนักงาน)

**Acceptance Criteria:**
- เลือกได้หลาย columns เป็น lookup key
- ระบบจะรวม key ทั้งหมดเป็น composite key
- Lookup จะสำเร็จต่อเมื่อ key ทุกตัวตรงกัน

### BR-5: Lookup from Multiple Sheets
**As a** user  
**I want to** เลือก sheet ที่ต้องการจากไฟล์ lookup table  
**So that** ฉันสามารถใช้ข้อมูลจาก sheet ที่ต้องการได้

**Acceptance Criteria:**
- แสดงรายชื่อ sheets ทั้งหมดจากไฟล์ lookup table
- เลือกได้ว่าจะใช้ sheet ไหนเป็น lookup table
- รองรับการ lookup จากหลาย sheets (ถ้าไม่เจอใน sheet แรก ให้ลองใน sheet ถัดไป)

### BR-6: Performance for Large Files
**As a** user  
**I want to** ระบบทำงานได้เร็วแม้กับไฟล์ขนาดใหญ่  
**So that** ฉันไม่ต้องรอนานเกินไปสำหรับการ lookup

**Acceptance Criteria:**
- ใช้ hash-based lookup (dictionary) แทน linear search
- แสดง progress bar ระหว่างทำงาน
- รองรับไฟล์ขนาดใหญ่ (100,000+ rows)

### BR-7: Preview Before Apply
**As a** user  
**I want to** ดูตัวอย่างผลลัพธ์ก่อนทำการ lookup จริง  
**So that** ฉันมั่นใจว่าการตั้งค่าถูกต้อง

**Acceptance Criteria:**
- แสดงตัวอย่าง 10-20 แถวแรกของผลลัพธ์
- แสดงจำนวนแถวที่จะได้รับผลกระทบ
- แสดงจำนวนแถวที่คาดว่าจะ lookup ไม่เจอ

## Functional Requirements

### FR-1: Lookup Configuration
ระบบต้องมี UI สำหรับตั้งค่า lookup:
- เลือกไฟล์หลัก (main file) และ sheet
- เลือกไฟล์อ้างอิง (lookup table file) และ sheet
- เลือก lookup key column(s) จากทั้งสองไฟล์
- เลือก return columns ที่ต้องการจาก lookup table
- กำหนดชื่อ column ใหม่ (optional)
- กำหนดค่าเริ่มต้นสำหรับกรณีไม่เจอข้อมูล

### FR-2: Lookup Execution
ระบบต้องสามารถ:
- โหลดข้อมูลจาก lookup table เข้า memory
- สร้าง hash table/dictionary สำหรับ lookup key
- วนลูปแต่ละแถวของไฟล์หลัก
- ค้นหาข้อมูลจาก lookup table ด้วย key
- เติมข้อมูลที่เจอลงใน columns ใหม่
- จัดการกรณีไม่เจอข้อมูล

### FR-3: Result Export
ระบบต้องสามารถ:
- บันทึกผลลัพธ์เป็นไฟล์ Excel ใหม่
- เก็บข้อมูลเดิมทั้งหมดไว้
- เพิ่ม columns ใหม่จากการ lookup
- แสดงสถิติการ lookup (จำนวนที่เจอ/ไม่เจอ)

## Non-Functional Requirements

### NFR-1: Performance
- Lookup ต้องใช้เวลาไม่เกิน 5 วินาทีสำหรับไฟล์ 10,000 แถว
- ใช้ memory ไม่เกิน 500MB สำหรับไฟล์ 100,000 แถว

### NFR-2: Usability
- UI ต้องใช้งานง่าย เข้าใจได้ภายใน 2 นาที
- แสดง error message ที่ชัดเจนเมื่อมีปัญหา
- รองรับภาษาไทยและอังกฤษ

### NFR-3: Reliability
- จัดการ error cases ได้ถูกต้อง (ไฟล์เสีย, column ไม่มี, etc.)
- ไม่ crash เมื่อเจอข้อมูลผิดปกติ
- Validate input ก่อนทำงาน

## User Stories

### US-1: Basic Lookup
```
Given ฉันมีไฟล์ "พนักงาน.xlsx" ที่มีคอลัมน์ "รหัสพนักงาน"
And ฉันมีไฟล์ "ข้อมูลเงินเดือน.xlsx" ที่มีคอลัมน์ "รหัสพนักงาน" และ "เงินเดือน"
When ฉันทำ lookup โดยใช้ "รหัสพนักงาน" เป็น key
And เลือกดึงคอลัมน์ "เงินเดือน"
Then ระบบจะเพิ่มคอลัมน์ "เงินเดือน" ในไฟล์ "พนักงาน.xlsx"
And แต่ละแถวจะมีเงินเดือนที่ตรงกับรหัสพนักงาน
```

### US-2: Multiple Columns Lookup
```
Given ฉันต้องการดึงหลายคอลัมน์พร้อมกัน
When ฉันเลือก "เงินเดือน", "แผนก", "ตำแหน่ง" จาก lookup table
Then ระบบจะเพิ่มทั้ง 3 คอลัมน์ในไฟล์หลัก
And ข้อมูลทั้ง 3 คอลัมน์จะถูกต้องตาม lookup key
```

### US-3: Handle Not Found
```
Given มีพนักงานบางคนที่ไม่มีในไฟล์เงินเดือน
When ฉันตั้งค่าให้ใส่ "N/A" สำหรับกรณีไม่เจอ
Then แถวที่ lookup ไม่เจอจะแสดง "N/A"
And ระบบจะรายงานว่ามี X แถวที่ไม่เจอข้อมูล
```

### US-4: Composite Key Lookup
```
Given ฉันต้องการ lookup จาก 2 keys: "รหัสสาขา" และ "รหัสพนักงาน"
When ฉันเลือกทั้ง 2 คอลัมน์เป็น lookup key
Then ระบบจะหาข้อมูลที่ตรงกันทั้ง 2 คอลัมน์
And จะเจอเฉพาะแถวที่ key ทั้งคู่ตรงกัน
```

## Constraints

1. **File Format**: รองรับเฉพาะไฟล์ .xlsx และ .xls
2. **Memory**: ต้องโหลด lookup table ทั้งหมดเข้า memory
3. **Duplicate Keys**: ถ้า lookup table มี key ซ้ำ จะใช้ค่าแรกที่เจอ
4. **Data Types**: รองรับ string, number, date สำหรับ lookup key

## Success Metrics

1. **Accuracy**: Lookup ถูกต้อง 100% สำหรับ test cases
2. **Performance**: ทำงานเสร็จภายใน 10 วินาทีสำหรับไฟล์ 50,000 แถว
3. **Usability**: ผู้ใช้สามารถทำ lookup สำเร็จในครั้งแรกโดยไม่ต้องอ่าน manual
4. **Reliability**: Error rate < 1% ในการใช้งานจริง

## Out of Scope (Phase 1)

- Fuzzy matching (ค้นหาแบบคล้ายๆ)
- Regular expression matching
- Lookup จากหลายไฟล์พร้อมกัน (cascade lookup)
- Reverse lookup (หาจากค่าที่ return กลับไปหา key)
- Real-time lookup (update อัตโนมัติเมื่อไฟล์เปลี่ยน)
