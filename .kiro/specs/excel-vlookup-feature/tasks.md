# Tasks: Excel VLOOKUP/XLOOKUP Feature

## Implementation Plan

---

- [x] 1. Domain Layer - LookupConfig Value Object
  - [ ] 1.1 สร้าง `LookupConfig` dataclass ใน `src/domain/processing_options.py`
    - fields: `lookup_key_columns` (tuple), `return_columns` (tuple), `not_found_value` (str|None), `output_column_names` (dict optional)
  - [ ] 1.2 เพิ่ม validation: lookup_key_columns ต้องไม่ว่าง, return_columns ต้องไม่ว่าง
  - [ ] 1.3 เขียน unit tests สำหรับ LookupConfig validation

- [ ] 2. Domain Layer - LookupTable Entity
  - [ ] 2.1 สร้าง `LookupTable` dataclass ใน `src/domain/entities.py`
    - fields: `path` (FilePath), `sheet_name` (SheetName), `config` (LookupConfig)
  - [ ] 2.2 เขียน unit tests สำหรับ LookupTable

- [ ] 3. Application Layer - ILookupService Interface
  - [ ] 3.1 เพิ่ม `ILookupService` abstract class ใน `src/application/interfaces.py`
    - method: `lookup(main_df, lookup_table, config) -> DataFrame`
    - method: `build_lookup_index(lookup_df, key_columns) -> dict`
  - [ ] 3.2 เขียน unit tests สำหรับ interface contract

- [ ] 4. Infrastructure Layer - LookupService Implementation
  - [ ] 4.1 สร้าง `src/application/services/lookup_service.py`
  - [ ] 4.2 Implement `build_lookup_index()` - สร้าง dict จาก key → row data
    - รองรับ single key และ composite key (tuple)
    - ถ้า key ซ้ำ ใช้ค่าแรก
  - [ ] 4.3 Implement `lookup()` method
    - วนลูปแต่ละแถวของ main_df
    - ค้นหาจาก index dict
    - เติมค่าที่เจอ หรือ not_found_value ถ้าไม่เจอ
    - รองรับ output_column_names สำหรับ rename columns
  - [ ] 4.4 เพิ่ม logging: จำนวนแถวที่เจอ/ไม่เจอ
  - [ ] 4.5 เขียน unit tests ครอบคลุม:
    - basic single key lookup
    - composite key lookup
    - multiple return columns
    - not found → null
    - not found → custom value
    - duplicate keys in lookup table

- [ ] 5. Property-Based Tests สำหรับ LookupService
  - [ ] 5.1 สร้าง `tests/property/test_lookup_properties.py`
  - [ ] 5.2 Property: ทุกแถวที่ key ตรงกันต้องได้ค่าที่ถูกต้อง
  - [ ] 5.3 Property: จำนวนแถวใน output ต้องเท่ากับ input เสมอ
  - [ ] 5.4 Property: แถวที่ key ไม่ตรงต้องได้ not_found_value เสมอ
  - [ ] 5.5 Property: column เดิมใน main_df ต้องไม่ถูกเปลี่ยนแปลง

- [ ] 6. UI Layer - LookupDialog
  - [ ] 6.1 สร้าง `src/ui/lookup_dialog.py`
  - [ ] 6.2 Section 1: เลือกไฟล์ lookup table (file picker + sheet selector)
  - [ ] 6.3 Section 2: เลือก lookup key columns (จาก main file และ lookup file)
  - [ ] 6.4 Section 3: เลือก return columns จาก lookup file
  - [ ] 6.5 Section 4: ตั้งค่า not_found_value (dropdown: null, "N/A", custom)
  - [ ] 6.6 Section 5: Preview ผลลัพธ์ 10 แถวแรก
  - [ ] 6.7 ปุ่ม OK/Cancel

- [ ] 7. Integration - เชื่อม LookupDialog กับ MainWindow
  - [ ] 7.1 เพิ่มปุ่ม "VLOOKUP" ใน `src/ui/main_window.py`
  - [ ] 7.2 เมื่อกดปุ่ม ให้เปิด LookupDialog
  - [ ] 7.3 รับ LookupConfig จาก dialog
  - [ ] 7.4 เรียก LookupService.lookup() ใน background thread
  - [ ] 7.5 แสดง progress ระหว่างทำงาน
  - [ ] 7.6 บันทึกผลลัพธ์เป็นไฟล์ Excel ใหม่
  - [ ] 7.7 แสดงสถิติ: "พบ X/Y แถว (Z% match)"

- [ ] 8. Integration Tests
  - [ ] 8.1 สร้าง `tests/integration/test_lookup_service.py`
  - [ ] 8.2 Test: lookup ด้วยไฟล์ Excel จริง
  - [ ] 8.3 Test: composite key lookup
  - [ ] 8.4 Test: ไฟล์ขนาดใหญ่ (10,000+ rows) ต้องเสร็จภายใน 5 วินาที
  - [ ] 8.5 Test: ไฟล์ที่มี key ซ้ำใน lookup table

- [-] 9. Build & Release
  - [x] 9.1 อัปเดต version ใน `build.py` (เพิ่ม minor version)
  - [x] 9.2 Build .exe ใหม่
  - [ ] 9.3 ทดสอบ .exe กับไฟล์จริง
