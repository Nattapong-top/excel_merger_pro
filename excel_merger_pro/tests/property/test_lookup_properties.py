# File: tests/property/test_lookup_properties.py
"""
Property-Based Tests for LookupService

**Validates: Requirements BR-1, BR-3, BR-4, BR-6**

Properties tested:
- P1: Every matched row gets the correct value from lookup table
- P2: Output row count always equals input row count
- P3: Unmatched rows always get not_found_value
- P4: Original columns in main_df are never modified
"""

import pytest
import pandas as pd
import math
from hypothesis import given, settings, assume
from hypothesis import strategies as st

from src.application.services.lookup_service import LookupService
from src.domain.processing_options import LookupConfig


# ─── Strategies ────────────────────────────────────────────────────────────────

# Safe column name: non-empty string, no special chars that break pandas
safe_col_name = st.text(
    alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), whitelist_characters="_"),
    min_size=1,
    max_size=10,
).filter(lambda s: s[0].isalpha())

# Safe cell value: string or integer
safe_value = st.one_of(st.integers(min_value=-1000, max_value=1000), st.text(min_size=0, max_size=10))

# Key value: always a non-empty string (keys are stringified during lookup)
key_value = st.text(
    alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")),
    min_size=1,
    max_size=8,
)


def make_service():
    return LookupService()


# ─── Property 1: Matched rows get correct values ───────────────────────────────

@given(
    keys=st.lists(key_value, min_size=1, max_size=20, unique=True),
    return_val=st.integers(min_value=0, max_value=9999),
)
@settings(max_examples=50)
def test_property_matched_rows_get_correct_value(keys, return_val):
    """
    **Validates: Requirements BR-1**
    Property: For every row in main_df whose key exists in lookup_df,
    the returned value must equal the value from lookup_df.
    """
    svc = make_service()

    # Build lookup_df: each key maps to return_val
    lookup_df = pd.DataFrame({
        "id": keys,
        "value": [return_val] * len(keys),
    })

    # main_df uses a subset of keys (all guaranteed to match)
    main_df = pd.DataFrame({"emp_id": keys})

    config = LookupConfig(
        lookup_key_columns=("emp_id",),
        lookup_table_key_columns=("id",),
        return_columns=("value",),
    )

    result = svc.lookup(main_df, lookup_df, config)

    # Every row must have the correct value
    for i, key in enumerate(keys):
        assert result.loc[i, "value"] == return_val, (
            f"Row {i} with key '{key}' expected {return_val}, got {result.loc[i, 'value']}"
        )


# ─── Property 2: Output row count equals input row count ──────────────────────

@given(
    main_keys=st.lists(key_value, min_size=1, max_size=30),
    lookup_keys=st.lists(key_value, min_size=1, max_size=20, unique=True),
)
@settings(max_examples=50)
def test_property_output_row_count_equals_input(main_keys, lookup_keys):
    """
    **Validates: Requirements BR-1, BR-3**
    Property: len(result) == len(main_df) always, regardless of matches.
    """
    svc = make_service()

    main_df = pd.DataFrame({"emp_id": main_keys})
    lookup_df = pd.DataFrame({
        "id": lookup_keys,
        "salary": list(range(len(lookup_keys))),
    })

    config = LookupConfig(
        lookup_key_columns=("emp_id",),
        lookup_table_key_columns=("id",),
        return_columns=("salary",),
    )

    result = svc.lookup(main_df, lookup_df, config)

    assert len(result) == len(main_df), (
        f"Expected {len(main_df)} rows, got {len(result)}"
    )


# ─── Property 3: Unmatched rows get not_found_value ───────────────────────────

@given(
    main_keys=st.lists(
        st.text(alphabet="ABCDEFGHIJKLMNOP", min_size=3, max_size=5),
        min_size=1,
        max_size=20,
    ),
    not_found=st.one_of(st.none(), st.just("N/A"), st.just("NOT_FOUND"), st.just("0")),
)
@settings(max_examples=50)
def test_property_unmatched_rows_get_not_found_value(main_keys, not_found):
    """
    **Validates: Requirements BR-3**
    Property: Any row whose key is NOT in lookup_df must have not_found_value
    in all return columns.
    """
    svc = make_service()

    # Lookup table uses completely different keys (digits only)
    lookup_keys = ["1111", "2222", "3333"]
    lookup_df = pd.DataFrame({
        "id": lookup_keys,
        "salary": [100, 200, 300],
    })

    # main_keys are letters only - guaranteed no match
    assume(all(k not in lookup_keys for k in main_keys))

    main_df = pd.DataFrame({"emp_id": main_keys})

    config = LookupConfig(
        lookup_key_columns=("emp_id",),
        lookup_table_key_columns=("id",),
        return_columns=("salary",),
        not_found_value=not_found,
    )

    result = svc.lookup(main_df, lookup_df, config)

    for i in range(len(result)):
        val = result.loc[i, "salary"]
        if not_found is None:
            # Should be NaN or None
            is_missing = val is None or (isinstance(val, float) and math.isnan(val))
            assert is_missing, f"Row {i}: expected NaN/None, got {val!r}"
        else:
            assert val == not_found, f"Row {i}: expected {not_found!r}, got {val!r}"


# ─── Property 4: Original columns in main_df are not modified ─────────────────

@given(
    n_rows=st.integers(min_size=1, max_size=20) if False else st.integers(min_value=1, max_value=20),
    extra_col_values=st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=20),
)
@settings(max_examples=50)
def test_property_original_columns_not_modified(n_rows, extra_col_values):
    """
    **Validates: Requirements BR-1**
    Property: All original columns in main_df retain their exact values
    after lookup, regardless of matches.
    """
    assume(len(extra_col_values) >= n_rows)
    svc = make_service()

    keys = [f"K{i}" for i in range(n_rows)]
    original_values = extra_col_values[:n_rows]

    main_df = pd.DataFrame({
        "emp_id": keys,
        "original_col": original_values,
    })

    # Lookup table has some matches, some not
    half = max(1, n_rows // 2)
    lookup_df = pd.DataFrame({
        "id": keys[:half],
        "salary": list(range(half)),
    })

    config = LookupConfig(
        lookup_key_columns=("emp_id",),
        lookup_table_key_columns=("id",),
        return_columns=("salary",),
        not_found_value="N/A",
    )

    result = svc.lookup(main_df, lookup_df, config)

    # emp_id and original_col must be unchanged
    assert list(result["emp_id"]) == keys, "emp_id column was modified"
    assert list(result["original_col"]) == original_values, "original_col was modified"
