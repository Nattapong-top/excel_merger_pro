# File: tests/unit/test_lookup_table.py
"""
Unit tests for LookupTable entity
"""

import pytest
from src.domain.entities import LookupTable
from src.domain.value_objects import FilePath, SheetName
from src.domain.processing_options import LookupConfig


class TestLookupTable:
    def _make_config(self):
        return LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )

    def test_create_lookup_table(self):
        config = self._make_config()
        table = LookupTable(
            path=FilePath("lookup.xlsx"),
            sheet_name=SheetName("Sheet1"),
            config=config,
        )
        assert table.path.value == "lookup.xlsx"
        assert table.sheet_name.value == "Sheet1"
        assert table.config == config

    def test_lookup_table_stores_path(self):
        config = self._make_config()
        table = LookupTable(
            path=FilePath("/data/employees.xlsx"),
            sheet_name=SheetName("Employees"),
            config=config,
        )
        assert table.path.value == "/data/employees.xlsx"

    def test_lookup_table_stores_sheet_name(self):
        config = self._make_config()
        table = LookupTable(
            path=FilePath("data.xlsx"),
            sheet_name=SheetName("Salary"),
            config=config,
        )
        assert table.sheet_name.value == "Salary"

    def test_lookup_table_stores_config(self):
        config = LookupConfig(
            lookup_key_columns=("branch", "emp"),
            lookup_table_key_columns=("branch_code", "emp_code"),
            return_columns=("salary", "dept"),
            not_found_value="N/A",
        )
        table = LookupTable(
            path=FilePath("data.xlsx"),
            sheet_name=SheetName("Sheet1"),
            config=config,
        )
        assert table.config.not_found_value == "N/A"
        assert len(table.config.lookup_key_columns) == 2
