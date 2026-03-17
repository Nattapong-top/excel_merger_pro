# File: tests/integration/test_lookup_service.py
"""
Integration Tests for LookupService

Tests use real temporary Excel files to validate end-to-end lookup behavior.

Test cases:
- 8.2 Basic lookup with real Excel files
- 8.3 Composite key lookup with real Excel files
- 8.4 Large file performance (10,000+ rows within 5 seconds)
- 8.5 Duplicate keys in lookup table (first value wins)
"""

import pytest
import time
import tempfile
import os
import pandas as pd

from src.application.services.lookup_service import LookupService
from src.domain.processing_options import LookupConfig
from src.domain.value_objects import FilePath, SheetName


# ─── Helpers ──────────────────────────────────────────────────────────────────

def write_excel(df: pd.DataFrame, path: str, sheet: str = "Sheet1"):
    """Write DataFrame to Excel file."""
    df.to_excel(path, sheet_name=sheet, index=False)


def read_excel(path: str, sheet: str = "Sheet1") -> pd.DataFrame:
    """Read DataFrame from Excel file."""
    return pd.read_excel(path, sheet_name=sheet)


# ─── Test 8.2: Basic lookup with real Excel files ─────────────────────────────

class TestBasicLookupWithRealFiles:
    def test_single_key_lookup_from_excel(self, tmp_path):
        """Lookup salary from a real Excel file using employee ID as key."""
        # Create main file
        main_df = pd.DataFrame({
            "emp_id": ["E001", "E002", "E003", "E004"],
            "name": ["Alice", "Bob", "Charlie", "Dave"],
        })

        # Create lookup file
        lookup_df = pd.DataFrame({
            "id": ["E001", "E002", "E003"],
            "salary": [50000, 60000, 70000],
            "department": ["HR", "IT", "Finance"],
        })

        main_path = str(tmp_path / "main.xlsx")
        lookup_path = str(tmp_path / "lookup.xlsx")
        write_excel(main_df, main_path)
        write_excel(lookup_df, lookup_path)

        # Read back from Excel (simulates real usage)
        main_read = read_excel(main_path)
        lookup_read = read_excel(lookup_path)

        svc = LookupService()
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary", "department"),
            not_found_value="N/A",
        )

        result = svc.lookup(main_read, lookup_read, config)

        # Verify results
        assert len(result) == 4
        assert result.loc[0, "salary"] == 50000
        assert result.loc[1, "salary"] == 60000
        assert result.loc[2, "salary"] == 70000
        assert result.loc[3, "salary"] == "N/A"  # Dave not in lookup

        assert result.loc[0, "department"] == "HR"
        assert result.loc[3, "department"] == "N/A"

    def test_original_data_preserved_after_excel_roundtrip(self, tmp_path):
        """Original columns must be intact after reading from Excel and doing lookup."""
        main_df = pd.DataFrame({
            "code": ["A", "B"],
            "value": [100, 200],
        })
        lookup_df = pd.DataFrame({
            "code": ["A"],
            "extra": ["found"],
        })

        main_path = str(tmp_path / "main.xlsx")
        lookup_path = str(tmp_path / "lookup.xlsx")
        write_excel(main_df, main_path)
        write_excel(lookup_df, lookup_path)

        main_read = read_excel(main_path)
        lookup_read = read_excel(lookup_path)

        svc = LookupService()
        config = LookupConfig(
            lookup_key_columns=("code",),
            lookup_table_key_columns=("code",),
            return_columns=("extra",),
        )

        result = svc.lookup(main_read, lookup_read, config)

        assert list(result["code"]) == ["A", "B"]
        assert list(result["value"]) == [100, 200]


# ─── Test 8.3: Composite key lookup ──────────────────────────────────────────

class TestCompositeKeyLookupWithRealFiles:
    def test_composite_key_lookup_from_excel(self, tmp_path):
        """Lookup using (branch_id, emp_id) composite key from real Excel files."""
        main_df = pd.DataFrame({
            "branch": ["BKK", "BKK", "CNX", "CNX"],
            "emp_id": ["001", "002", "001", "003"],
            "name": ["Alice", "Bob", "Charlie", "Dave"],
        })

        lookup_df = pd.DataFrame({
            "branch_code": ["BKK", "BKK", "CNX"],
            "emp_code": ["001", "002", "001"],
            "salary": [55000, 65000, 45000],
        })

        main_path = str(tmp_path / "main.xlsx")
        lookup_path = str(tmp_path / "lookup.xlsx")
        write_excel(main_df, main_path)
        write_excel(lookup_df, lookup_path)

        main_read = read_excel(main_path)
        lookup_read = read_excel(lookup_path)

        # Convert numeric columns to string for key matching
        main_read["emp_id"] = main_read["emp_id"].astype(str)
        lookup_read["emp_code"] = lookup_read["emp_code"].astype(str)

        svc = LookupService()
        config = LookupConfig(
            lookup_key_columns=("branch", "emp_id"),
            lookup_table_key_columns=("branch_code", "emp_code"),
            return_columns=("salary",),
            not_found_value=0,
        )

        result = svc.lookup(main_read, lookup_read, config)

        assert len(result) == 4
        assert result.loc[0, "salary"] == 55000   # BKK-001
        assert result.loc[1, "salary"] == 65000   # BKK-002
        assert result.loc[2, "salary"] == 45000   # CNX-001
        assert result.loc[3, "salary"] == 0       # CNX-003 not found

    def test_composite_key_no_false_positives(self, tmp_path):
        """Ensure partial key match does NOT produce a result."""
        main_df = pd.DataFrame({
            "a": ["X", "X"],
            "b": ["1", "2"],
        })
        lookup_df = pd.DataFrame({
            "a": ["X"],
            "b": ["1"],
            "val": ["found"],
        })

        main_path = str(tmp_path / "main.xlsx")
        lookup_path = str(tmp_path / "lookup.xlsx")
        write_excel(main_df, main_path)
        write_excel(lookup_df, lookup_path)

        main_read = read_excel(main_path)
        lookup_read = read_excel(lookup_path)
        main_read["b"] = main_read["b"].astype(str)
        lookup_read["b"] = lookup_read["b"].astype(str)

        svc = LookupService()
        config = LookupConfig(
            lookup_key_columns=("a", "b"),
            lookup_table_key_columns=("a", "b"),
            return_columns=("val",),
            not_found_value="MISSING",
        )

        result = svc.lookup(main_read, lookup_read, config)
        assert result.loc[0, "val"] == "found"
        assert result.loc[1, "val"] == "MISSING"


# ─── Test 8.4: Large file performance ────────────────────────────────────────

class TestLargeFileLookupPerformance:
    def test_10000_rows_within_5_seconds(self, tmp_path):
        """Lookup on 10,000-row main file must complete within 5 seconds."""
        n = 10_000
        keys = [f"K{i:05d}" for i in range(n)]

        main_df = pd.DataFrame({
            "emp_id": keys,
            "name": [f"Employee {i}" for i in range(n)],
        })

        # Lookup table has all keys
        lookup_df = pd.DataFrame({
            "id": keys,
            "salary": list(range(n)),
            "dept": [f"Dept{i % 10}" for i in range(n)],
        })

        main_path = str(tmp_path / "main_large.xlsx")
        lookup_path = str(tmp_path / "lookup_large.xlsx")
        write_excel(main_df, main_path)
        write_excel(lookup_df, lookup_path)

        main_read = read_excel(main_path)
        lookup_read = read_excel(lookup_path)

        svc = LookupService()
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary", "dept"),
        )

        start = time.time()
        result = svc.lookup(main_read, lookup_read, config)
        elapsed = time.time() - start

        assert len(result) == n
        assert elapsed < 5.0, f"Lookup took {elapsed:.2f}s, expected < 5s"

    def test_10000_rows_all_matched(self, tmp_path):
        """All 10,000 rows should be matched when keys are identical."""
        n = 10_000
        keys = [f"ID{i}" for i in range(n)]

        main_df = pd.DataFrame({"key": keys})
        lookup_df = pd.DataFrame({"key": keys, "value": list(range(n))})

        main_path = str(tmp_path / "main_perf.xlsx")
        lookup_path = str(tmp_path / "lookup_perf.xlsx")
        write_excel(main_df, main_path)
        write_excel(lookup_df, lookup_path)

        main_read = read_excel(main_path)
        lookup_read = read_excel(lookup_path)

        svc = LookupService()
        config = LookupConfig(
            lookup_key_columns=("key",),
            lookup_table_key_columns=("key",),
            return_columns=("value",),
        )

        result = svc.lookup(main_read, lookup_read, config)
        assert result["value"].notna().all()


# ─── Test 8.5: Duplicate keys in lookup table ────────────────────────────────

class TestDuplicateKeysInLookupTable:
    def test_duplicate_keys_first_value_wins(self, tmp_path):
        """When lookup table has duplicate keys, first occurrence must be used."""
        main_df = pd.DataFrame({"emp_id": ["E001", "E002"]})

        # E001 appears twice - first value (1000) should win
        lookup_df = pd.DataFrame({
            "id": ["E001", "E001", "E002"],
            "salary": [1000, 9999, 2000],
        })

        main_path = str(tmp_path / "main.xlsx")
        lookup_path = str(tmp_path / "lookup_dup.xlsx")
        write_excel(main_df, main_path)
        write_excel(lookup_df, lookup_path)

        main_read = read_excel(main_path)
        lookup_read = read_excel(lookup_path)

        svc = LookupService()
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )

        result = svc.lookup(main_read, lookup_read, config)

        assert result.loc[0, "salary"] == 1000, "First occurrence should win"
        assert result.loc[1, "salary"] == 2000

    def test_many_duplicates_all_resolved_to_first(self, tmp_path):
        """Multiple duplicate keys should all resolve to first occurrence."""
        main_df = pd.DataFrame({"key": ["A", "B", "C"]})

        # Each key appears 3 times in lookup
        lookup_df = pd.DataFrame({
            "key": ["A", "A", "A", "B", "B", "B", "C", "C", "C"],
            "val": [10, 20, 30, 40, 50, 60, 70, 80, 90],
        })

        main_path = str(tmp_path / "main.xlsx")
        lookup_path = str(tmp_path / "lookup_many_dup.xlsx")
        write_excel(main_df, main_path)
        write_excel(lookup_df, lookup_path)

        main_read = read_excel(main_path)
        lookup_read = read_excel(lookup_path)

        svc = LookupService()
        config = LookupConfig(
            lookup_key_columns=("key",),
            lookup_table_key_columns=("key",),
            return_columns=("val",),
        )

        result = svc.lookup(main_read, lookup_read, config)

        assert result.loc[0, "val"] == 10  # A → first
        assert result.loc[1, "val"] == 40  # B → first
        assert result.loc[2, "val"] == 70  # C → first
