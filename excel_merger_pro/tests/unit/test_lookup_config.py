# File: tests/unit/test_lookup_config.py
"""
Unit tests for LookupConfig value object

Tests validate:
- Valid single key config
- Valid composite key config
- Empty lookup_key_columns raises ValueError
- Empty return_columns raises ValueError
- Mismatched key column lengths raises ValueError
- not_found_value defaults to None
- output_column_names defaults to None
"""

import pytest
from src.domain.processing_options import LookupConfig


class TestLookupConfigValidSingleKey:
    def test_valid_single_key_config(self):
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )
        assert config.lookup_key_columns == ("emp_id",)
        assert config.lookup_table_key_columns == ("id",)
        assert config.return_columns == ("salary",)

    def test_not_found_value_defaults_to_none(self):
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )
        assert config.not_found_value is None

    def test_output_column_names_defaults_to_none(self):
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )
        assert config.output_column_names is None

    def test_custom_not_found_value(self):
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
            not_found_value="N/A",
        )
        assert config.not_found_value == "N/A"

    def test_custom_output_column_names(self):
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
            output_column_names={"salary": "monthly_salary"},
        )
        assert config.output_column_names == {"salary": "monthly_salary"}


class TestLookupConfigCompositeKey:
    def test_valid_composite_key_config(self):
        config = LookupConfig(
            lookup_key_columns=("branch_id", "emp_id"),
            lookup_table_key_columns=("branch", "employee"),
            return_columns=("salary", "department"),
        )
        assert len(config.lookup_key_columns) == 2
        assert len(config.lookup_table_key_columns) == 2

    def test_multiple_return_columns(self):
        config = LookupConfig(
            lookup_key_columns=("id",),
            lookup_table_key_columns=("id",),
            return_columns=("col_a", "col_b", "col_c"),
        )
        assert len(config.return_columns) == 3


class TestLookupConfigValidation:
    def test_empty_lookup_key_columns_raises_value_error(self):
        with pytest.raises(ValueError, match="lookup_key_columns cannot be empty"):
            LookupConfig(
                lookup_key_columns=(),
                lookup_table_key_columns=("id",),
                return_columns=("salary",),
            )

    def test_empty_lookup_table_key_columns_raises_value_error(self):
        with pytest.raises(ValueError, match="lookup_table_key_columns cannot be empty"):
            LookupConfig(
                lookup_key_columns=("emp_id",),
                lookup_table_key_columns=(),
                return_columns=("salary",),
            )

    def test_empty_return_columns_raises_value_error(self):
        with pytest.raises(ValueError, match="return_columns cannot be empty"):
            LookupConfig(
                lookup_key_columns=("emp_id",),
                lookup_table_key_columns=("id",),
                return_columns=(),
            )

    def test_mismatched_key_column_lengths_raises_value_error(self):
        with pytest.raises(ValueError, match="must have same length"):
            LookupConfig(
                lookup_key_columns=("branch_id", "emp_id"),
                lookup_table_key_columns=("id",),
                return_columns=("salary",),
            )

    def test_frozen_dataclass_is_immutable(self):
        config = LookupConfig(
            lookup_key_columns=("emp_id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )
        with pytest.raises((AttributeError, TypeError)):
            config.lookup_key_columns = ("other",)
