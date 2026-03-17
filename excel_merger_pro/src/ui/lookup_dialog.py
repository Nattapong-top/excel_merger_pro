# File: src/ui/lookup_dialog.py
"""
LookupDialog - UI สำหรับตั้งค่า VLOOKUP/XLOOKUP

Sections:
  1. เลือกไฟล์ lookup table + sheet
  2. เลือก lookup key columns (main ↔ lookup)
  3. เลือก return columns จาก lookup file
  4. ตั้งค่า not_found_value
  5. Preview 10 แถวแรก
  6. ปุ่ม OK / Cancel
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
from typing import List, Optional

from src.domain.processing_options import LookupConfig
from src.domain.value_objects import FilePath, SheetName


class LookupDialog(ctk.CTkToplevel):
    """Dialog สำหรับตั้งค่า VLOOKUP/XLOOKUP"""

    def __init__(self, parent, main_columns: List[str], lang_code: str = "th"):
        super().__init__(parent)

        self.main_columns = main_columns
        self.lang_code = lang_code
        self.result: Optional[LookupConfig] = None

        # State
        self._lookup_file_path: Optional[str] = None
        self._lookup_df = None          # DataFrame ของ lookup table
        self._lookup_columns: List[str] = []
        self._preview_df = None

        # Key pair rows: list of (main_col_var, lookup_col_var)
        self._key_pairs: list = []
        # Return column checkboxes: list of (col_name, BooleanVar)
        self._return_col_vars: list = []

        self.title("ตั้งค่า VLOOKUP / XLOOKUP")
        self.geometry("780x820")
        self.resizable(True, True)
        self.transient(parent)
        self.grab_set()

        self._build_ui()

    # ─── UI Construction ──────────────────────────────────────────────────────

    def _build_ui(self):
        """สร้าง UI ทั้งหมด"""
        # Scrollable main area
        self._scroll = ctk.CTkScrollableFrame(self, width=740, height=700)
        self._scroll.pack(fill="both", expand=True, padx=10, pady=10)

        self._build_section1(self._scroll)
        self._build_section2(self._scroll)
        self._build_section3(self._scroll)
        self._build_section4(self._scroll)
        self._build_section5(self._scroll)
        self._build_buttons()

    def _section_label(self, parent, text: str):
        ctk.CTkLabel(parent, text=text, font=ctk.CTkFont(size=13, weight="bold"),
                     anchor="w").pack(fill="x", padx=5, pady=(12, 4))

    # ── Section 1: เลือกไฟล์ lookup ──────────────────────────────────────────

    def _build_section1(self, parent):
        self._section_label(parent, "1. เลือกไฟล์ Lookup Table")

        frame = ctk.CTkFrame(parent)
        frame.pack(fill="x", padx=5, pady=4)

        self._file_label = ctk.CTkLabel(frame, text="(ยังไม่ได้เลือกไฟล์)", anchor="w",
                                        text_color="gray")
        self._file_label.pack(side="left", fill="x", expand=True, padx=10, pady=8)

        ctk.CTkButton(frame, text="เลือกไฟล์...", width=110,
                      command=self._pick_lookup_file).pack(side="right", padx=10, pady=8)

        # Sheet selector
        sheet_frame = ctk.CTkFrame(parent, fg_color="transparent")
        sheet_frame.pack(fill="x", padx=5, pady=2)

        ctk.CTkLabel(sheet_frame, text="Sheet:", width=60).pack(side="left", padx=5)
        self._sheet_var = ctk.StringVar(value="")
        self._sheet_menu = ctk.CTkOptionMenu(sheet_frame, variable=self._sheet_var,
                                             values=["(เลือกไฟล์ก่อน)"],
                                             command=self._on_sheet_selected, width=200)
        self._sheet_menu.pack(side="left", padx=5)

    # ── Section 2: Lookup Key Columns ─────────────────────────────────────────

    def _build_section2(self, parent):
        self._section_label(parent, "2. เลือก Lookup Key Columns")

        self._key_frame = ctk.CTkFrame(parent)
        self._key_frame.pack(fill="x", padx=5, pady=4)

        # Header row
        hdr = ctk.CTkFrame(self._key_frame, fg_color="transparent")
        hdr.pack(fill="x", padx=5, pady=(6, 2))
        ctk.CTkLabel(hdr, text="คอลัมน์จากไฟล์หลัก", width=220, anchor="w").pack(side="left", padx=5)
        ctk.CTkLabel(hdr, text="คอลัมน์จาก Lookup Table", width=220, anchor="w").pack(side="left", padx=5)

        self._key_rows_frame = ctk.CTkFrame(self._key_frame, fg_color="transparent")
        self._key_rows_frame.pack(fill="x", padx=5)

        # Add first key pair by default
        self._add_key_pair()

        btn_add = ctk.CTkButton(self._key_frame, text="+ เพิ่ม Key", width=100,
                                fg_color="transparent", border_width=1,
                                command=self._add_key_pair)
        btn_add.pack(anchor="w", padx=10, pady=6)

    def _add_key_pair(self):
        row = ctk.CTkFrame(self._key_rows_frame, fg_color="transparent")
        row.pack(fill="x", pady=2)

        main_var = ctk.StringVar(value=self.main_columns[0] if self.main_columns else "")
        lookup_var = ctk.StringVar(value=self._lookup_columns[0] if self._lookup_columns else "")

        main_menu = ctk.CTkOptionMenu(row, variable=main_var,
                                      values=self.main_columns or ["(ไม่มีคอลัมน์)"],
                                      width=220)
        main_menu.pack(side="left", padx=5)

        lookup_menu = ctk.CTkOptionMenu(row, variable=lookup_var,
                                        values=self._lookup_columns or ["(โหลดไฟล์ก่อน)"],
                                        width=220)
        lookup_menu.pack(side="left", padx=5)

        # Remove button (only if more than 1 pair)
        def remove_row():
            if len(self._key_pairs) > 1:
                idx = next(i for i, (r, _, _) in enumerate(self._key_pairs) if r is row)
                self._key_pairs.pop(idx)
                row.destroy()

        ctk.CTkButton(row, text="✕", width=30, fg_color="gray",
                      command=remove_row).pack(side="left", padx=4)

        self._key_pairs.append((row, main_var, lookup_var))

    # ── Section 3: Return Columns ─────────────────────────────────────────────

    def _build_section3(self, parent):
        self._section_label(parent, "3. เลือก Return Columns จาก Lookup Table")

        self._return_frame = ctk.CTkScrollableFrame(parent, height=120)
        self._return_frame.pack(fill="x", padx=5, pady=4)

        self._return_placeholder = ctk.CTkLabel(
            self._return_frame, text="(โหลดไฟล์ lookup ก่อน)", text_color="gray")
        self._return_placeholder.pack(pady=10)

    def _refresh_return_columns(self):
        """อัปเดต checkboxes ของ return columns"""
        for w in self._return_frame.winfo_children():
            w.destroy()
        self._return_col_vars.clear()

        if not self._lookup_columns:
            ctk.CTkLabel(self._return_frame, text="(ไม่มีคอลัมน์)", text_color="gray").pack()
            return

        for col in self._lookup_columns:
            var = ctk.BooleanVar(value=False)
            ctk.CTkCheckBox(self._return_frame, text=col, variable=var).pack(
                anchor="w", padx=10, pady=2)
            self._return_col_vars.append((col, var))

    # ── Section 4: Not Found Value ────────────────────────────────────────────

    def _build_section4(self, parent):
        self._section_label(parent, "4. ค่าเมื่อไม่เจอข้อมูล (Not Found Value)")

        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=5, pady=4)

        self._not_found_mode = ctk.StringVar(value="null")
        options = [("ว่าง (null/NaN)", "null"), ("N/A", "na"), ("กำหนดเอง", "custom")]

        for text, val in options:
            ctk.CTkRadioButton(frame, text=text, variable=self._not_found_mode,
                               value=val, command=self._on_not_found_mode_change
                               ).pack(side="left", padx=10, pady=6)

        self._custom_entry = ctk.CTkEntry(frame, placeholder_text="ระบุค่า...", width=120,
                                          state="disabled")
        self._custom_entry.pack(side="left", padx=10)

    def _on_not_found_mode_change(self):
        mode = self._not_found_mode.get()
        self._custom_entry.configure(state="normal" if mode == "custom" else "disabled")

    # ── Section 5: Preview ────────────────────────────────────────────────────

    def _build_section5(self, parent):
        self._section_label(parent, "5. Preview ผลลัพธ์ (10 แถวแรก)")

        btn_frame = ctk.CTkFrame(parent, fg_color="transparent")
        btn_frame.pack(fill="x", padx=5)

        ctk.CTkButton(btn_frame, text="🔍 แสดง Preview", width=140,
                      command=self._run_preview).pack(side="left", padx=5, pady=4)

        self._preview_status = ctk.CTkLabel(btn_frame, text="", text_color="gray")
        self._preview_status.pack(side="left", padx=10)

        self._preview_box = ctk.CTkTextbox(parent, height=140, font=("Consolas", 11))
        self._preview_box.pack(fill="x", padx=5, pady=4)
        self._preview_box.insert("0.0", "(กด 'แสดง Preview' เพื่อดูตัวอย่าง)")

    # ── Buttons ───────────────────────────────────────────────────────────────

    def _build_buttons(self):
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=(0, 10))

        ctk.CTkButton(btn_frame, text="ยกเลิก", width=120, fg_color="gray",
                      hover_color="darkgray", command=self._on_cancel
                      ).pack(side="right", padx=5)

        ctk.CTkButton(btn_frame, text="ตกลง", width=120, fg_color="#2CC985",
                      hover_color="#1aaa6e", command=self._on_ok
                      ).pack(side="right", padx=5)

    # ─── Event Handlers ───────────────────────────────────────────────────────

    def _pick_lookup_file(self):
        path = filedialog.askopenfilename(
            title="เลือกไฟล์ Lookup Table",
            filetypes=[("Excel Files", "*.xlsx *.xls")]
        )
        if not path:
            return

        self._lookup_file_path = path
        import os
        self._file_label.configure(text=os.path.basename(path), text_color="white")

        # Load sheet names in background
        def load_sheets():
            try:
                from src.infrastructure.excel_reader import PandasSheetReader
                reader = PandasSheetReader()
                sheets = reader.get_sheet_names(FilePath(path))
                sheet_names = [s.value for s in sheets]
                self.after(0, lambda: self._update_sheets(sheet_names))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("ข้อผิดพลาด", str(e)))

        threading.Thread(target=load_sheets, daemon=True).start()

    def _update_sheets(self, sheet_names: List[str]):
        self._sheet_menu.configure(values=sheet_names)
        if sheet_names:
            self._sheet_var.set(sheet_names[0])
            self._on_sheet_selected(sheet_names[0])

    def _on_sheet_selected(self, sheet_name: str):
        if not self._lookup_file_path or not sheet_name:
            return

        def load_df():
            try:
                from src.infrastructure.excel_reader import PandasSheetReader
                reader = PandasSheetReader()
                df = reader.read_sheet(FilePath(self._lookup_file_path),
                                       SheetName(sheet_name))
                self.after(0, lambda: self._on_lookup_df_loaded(df))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("ข้อผิดพลาด", str(e)))

        threading.Thread(target=load_df, daemon=True).start()

    def _on_lookup_df_loaded(self, df):
        self._lookup_df = df
        self._lookup_columns = list(df.columns)

        # Update key pair dropdowns
        for _, _, lookup_var in self._key_pairs:
            lookup_var.set(self._lookup_columns[0] if self._lookup_columns else "")

        for row, main_var, lookup_var in self._key_pairs:
            for widget in row.winfo_children():
                if isinstance(widget, ctk.CTkOptionMenu):
                    # Second OptionMenu is the lookup one
                    pass
            # Rebuild key pair rows to refresh menus
        self._rebuild_key_pairs()

        # Refresh return columns
        self._refresh_return_columns()

    def _rebuild_key_pairs(self):
        """Rebuild key pair rows with updated lookup columns"""
        saved = [(mv.get(), lv.get()) for _, mv, lv in self._key_pairs]

        for row, _, _ in self._key_pairs:
            row.destroy()
        self._key_pairs.clear()

        for main_val, lookup_val in saved:
            self._add_key_pair()
            _, mv, lv = self._key_pairs[-1]
            if main_val in self.main_columns:
                mv.set(main_val)
            if lookup_val in self._lookup_columns:
                lv.set(lookup_val)

    def _run_preview(self):
        """สร้าง preview ด้วย config ปัจจุบัน"""
        config = self._build_config(preview=True)
        if config is None:
            return

        if self._lookup_df is None:
            self._preview_status.configure(text="โหลดไฟล์ lookup ก่อน", text_color="orange")
            return

        def do_preview():
            try:
                from src.application.services.lookup_service import LookupService
                svc = LookupService()
                # Use first 10 rows of a dummy main_df for preview
                import pandas as pd
                preview_main = pd.DataFrame({
                    col: [self._lookup_df[col].iloc[i] if i < len(self._lookup_df) else ""
                          for i in range(min(10, len(self._lookup_df)))]
                    for col in config.lookup_key_columns
                    if col in self._lookup_df.columns
                }) if not self.main_columns else None

                # Use lookup_df itself as preview source
                preview_df = self._lookup_df.head(10).copy()
                result = svc.lookup(preview_df, self._lookup_df, config)
                self.after(0, lambda: self._show_preview(result))
            except Exception as e:
                self.after(0, lambda: self._preview_status.configure(
                    text=f"ข้อผิดพลาด: {e}", text_color="red"))

        threading.Thread(target=do_preview, daemon=True).start()

    def _show_preview(self, df):
        self._preview_box.configure(state="normal")
        self._preview_box.delete("0.0", "end")
        try:
            text = df.head(10).to_string(index=False, max_cols=8)
        except Exception:
            text = str(df.head(10))
        self._preview_box.insert("0.0", text)
        self._preview_status.configure(
            text=f"แสดง {min(10, len(df))}/{len(df)} แถว", text_color="gray")

    # ─── Config Building ──────────────────────────────────────────────────────

    def _build_config(self, preview: bool = False) -> Optional[LookupConfig]:
        """สร้าง LookupConfig จาก UI state ปัจจุบัน"""
        # Key columns
        main_keys = tuple(mv.get() for _, mv, _ in self._key_pairs if mv.get())
        lookup_keys = tuple(lv.get() for _, _, lv in self._key_pairs if lv.get())

        if not main_keys or not lookup_keys:
            if not preview:
                messagebox.showwarning("คำเตือน", "กรุณาเลือก Lookup Key Columns")
            return None

        if len(main_keys) != len(lookup_keys):
            if not preview:
                messagebox.showwarning("คำเตือน", "จำนวน key columns ต้องเท่ากัน")
            return None

        # Return columns
        return_cols = tuple(col for col, var in self._return_col_vars if var.get())
        if not return_cols:
            if not preview:
                messagebox.showwarning("คำเตือน", "กรุณาเลือก Return Columns อย่างน้อย 1 คอลัมน์")
            return None

        # Not found value
        mode = self._not_found_mode.get()
        if mode == "null":
            not_found = None
        elif mode == "na":
            not_found = "N/A"
        else:
            not_found = self._custom_entry.get().strip() or None

        try:
            return LookupConfig(
                lookup_key_columns=main_keys,
                lookup_table_key_columns=lookup_keys,
                return_columns=return_cols,
                not_found_value=not_found,
            )
        except ValueError as e:
            if not preview:
                messagebox.showerror("ข้อผิดพลาด", str(e))
            return None

    # ─── OK / Cancel ──────────────────────────────────────────────────────────

    def _on_ok(self):
        config = self._build_config()
        if config is None:
            return
        self.result = config
        self.grab_release()
        self.destroy()

    def _on_cancel(self):
        self.result = None
        self.grab_release()
        self.destroy()

    def get_result(self) -> Optional[LookupConfig]:
        """รับ LookupConfig หลังจาก dialog ปิด"""
        self.wait_window()
        return self.result

    def get_lookup_file_path(self) -> Optional[str]:
        """รับ path ของไฟล์ lookup table"""
        return self._lookup_file_path

    def get_lookup_sheet(self) -> Optional[str]:
        """รับชื่อ sheet ของ lookup table"""
        val = self._sheet_var.get()
        return val if val and val != "(เลือกไฟล์ก่อน)" else None
