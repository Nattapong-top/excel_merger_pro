# File: tests/unit/test_lookup_service.py
"""
Unit tests for LookupService

Tests cover:
- basic single key lookup
- composite key lookup
- multiple return columns
- not found → None (NaN)
- not found → custom string value "N/A"
- duplicate keys in lookup table (keep first)
- output_column_names rename
- original columns preserved
- row count preserved
"""

import pytest
import pandas as pd
import math
from src.application.services.lookup_service import LookupService
from src.domain.processing_options import LookupConfig


def make_service():
    return LookupService()


class TestBuildLookupIndex:
    def test_single_key_index(self):
        svc = make_service()
        df = pd.DataFrame({"id": ["A", "B", "C"], "val": [1, 2, 3]})
        index = svc.build_lookup_index(df, ("id",))
        assert "A" in index
        assert index["A"]["val"] == 1

    def test_composite_key_index(self):
        svc = make_service()
        df = pd.DataFrame({"branch": ["X", "X"], "emp": ["1", "2"], "salary": [100, 200]})
        index = svc.build_lookup_index(df, ("branch", "emp"))
        assert ("X", "1") in index
        assert index[("X", "1")]["salary"] == 100

    def test_duplicate_keys_keeps_first(self):
        svc = make_service()
        df = pd.DataFrame({"id": ["A", "A"], "val": [10, 99]})
        index = svc.build_lookup_index(df, ("id",))
        assert index["A"]["val"] == 10  # first occurrence


class TestLookupBasic:
    def test_basic_single_key_lookup(self):
        svc = make_service()
        main_df = pd.DataFrame({"emp_id": ["E1", "E2", "E3"]})
        lookup_df = pd.DataFrame({"id": ["E1", "E2", "E3"], "salary": [1000, 2000, 3000]})
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )
        result = svc.lookup(main_df, lookup_df, config)
        assert list(result["salary"]) == [1000, 2000, 3000]

    def test_row_count_preserved(self):
        svc = make_service()
        main_df = pd.DataFrame({"emp_id": ["E1", "E2", "E3", "E4"]})
        lookup_df = pd.DataFrame({"id": ["E1", "E2"], "salary": [1000, 2000]})
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )
        result = svc.lookup(main_df, lookup_df, config)
        assert len(result) == 4

    def test_original_columns_preserved(self):
        svc = make_service()
        main_df = pd.DataFrame({"emp_id": ["E1", "E2"], "name": ["Alice", "Bob"]})
        lookup_df = pd.DataFrame({"id": ["E1", "E2"], "salary": [1000, 2000]})
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )
        result = svc.lookup(main_df, lookup_df, config)
        assert list(result["emp_id"]) == ["E1", "E2"]
        assert list(result["name"]) == ["Alice", "Bob"]

    def test_original_df_not_mutated(self):
        svc = make_service()
        main_df = pd.DataFrame({"emp_id": ["E1"]})
        lookup_df = pd.DataFrame({"id": ["E1"], "salary": [1000]})
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )
        original_cols = list(main_df.columns)
        svc.lookup(main_df, lookup_df, config)
        assert list(main_df.columns) == original_cols


class TestLookupNotFound:
    def test_not_found_returns_none_by_default(self):
        svc = make_service()
        main_df = pd.DataFrame({"emp_id": ["E1", "MISSING"]})
        lookup_df = pd.DataFrame({"id": ["E1"], "salary": [1000]})
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )
        result = svc.lookup(main_df, lookup_df, config)
        # not_found_value=None → NaN in pandas
        assert result.loc[1, "salary"] is None or (
            isinstance(result.loc[1, "salary"], float) and math.isnan(result.loc[1, "salary"])
        )

    def test_not_found_returns_custom_value(self):
        svc = make_service()
        main_df = pd.DataFrame({"emp_id": ["E1", "MISSING"]})
        lookup_df = pd.DataFrame({"id": ["E1"], "salary": [1000]})
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
            not_found_value="N/A",
        )
        result = svc.lookup(main_df, lookup_df, config)
        assert result.loc[1, "salary"] == "N/A"


class TestLookupCompositeKey:
    def test_composite_key_lookup(self):
        svc = make_service()
        main_df = pd.DataFrame({
            "branch": ["X", "X", "Y"],
            "emp": ["1", "2", "1"],
        })
        lookup_df = pd.DataFrame({
            "branch_code": ["X", "X", "Y"],
            "emp_code": ["1", "2", "1"],
            "salary": [100, 200, 300],
        })
        config = LookupConfig(
            lookup_key_columns=("branch", "emp"),
            lookup_table_key_columns=("branch_code", "emp_code"),
            return_columns=("salary",),
        )
        result = svc.lookup(main_df, lookup_df, config)
        assert list(result["salary"]) == [100, 200, 300]

    def test_composite_key_partial_match(self):
        svc = make_service()
        main_df = pd.DataFrame({
            "branch": ["X", "X"],
            "emp": ["1", "99"],  # 99 not in lookup
        })
        lookup_df = pd.DataFrame({
            "branch_code": ["X"],
            "emp_code": ["1"],
            "salary": [100],
        })
        config = LookupConfig(
            lookup_key_columns=("branch", "emp"),
            lookup_table_key_columns=("branch_code", "emp_code"),
            return_columns=("salary",),
            not_found_value="N/A",
        )
        result = svc.lookup(main_df, lookup_df, config)
        assert result.loc[0, "salary"] == 100
        assert result.loc[1, "salary"] == "N/A"


class TestLookupMultipleReturnColumns:
    def test_multiple_return_columns(self):
        svc = make_service()
        main_df = pd.DataFrame({"emp_id": ["E1", "E2"]})
        lookup_df = pd.DataFrame({
            "id": ["E1", "E2"],
            "salary": [1000, 2000],
            "dept": ["HR", "IT"],
            "title": ["Manager", "Engineer"],
        })
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary", "dept", "title"),
        )
        result = svc.lookup(main_df, lookup_df, config)
        assert list(result["salary"]) == [1000, 2000]
        assert list(result["dept"]) == ["HR", "IT"]
        assert list(result["title"]) == ["Manager", "Engineer"]


class TestLookupOutputColumnNames:
    def test_output_column_names_rename(self):
        svc = make_service()
        main_df = pd.DataFrame({"emp_id": ["E1"]})
        lookup_df = pd.DataFrame({"id": ["E1"], "salary": [1000]})
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
            output_column_names={"salary": "monthly_salary"},
        )
        result = svc.lookup(main_df, lookup_df, config)
        assert "monthly_salary" in result.columns
        assert "salary" not in result.columns
        assert result.loc[0, "monthly_salary"] == 1000


class TestLookupDuplicateKeys:
    def test_duplicate_keys_in_lookup_table_keeps_first(self):
        svc = make_service()
        main_df = pd.DataFrame({"emp_id": ["E1"]})
        lookup_df = pd.DataFrame({
            "id": ["E1", "E1"],
            "salary": [1000, 9999],  # first should win
        })
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )
        result = svc.lookup(main_df, lookup_df, config)
        assert result.loc[0, "salary"] == 1000


class TestLookupWithLogger:
    def test_logger_called_on_lookup(self):
        messages = []

        class SpyLogger:
            def info(self, msg):
                messages.append(msg)

        svc = LookupService(logger=SpyLogger())
        main_df = pd.DataFrame({"emp_id": ["E1", "E2"]})
        lookup_df = pd.DataFrame({"id": ["E1"], "salary": [1000]})
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )
        svc.lookup(main_df, lookup_df, config)
        assert any("Lookup complete" in m for m in messages)
