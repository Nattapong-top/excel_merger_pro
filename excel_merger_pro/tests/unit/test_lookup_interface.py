# File: tests/unit/test_lookup_interface.py
"""
Unit tests for ILookupService interface contract
"""

import pytest
import pandas as pd
from src.application.interfaces import ILookupService
from src.domain.processing_options import LookupConfig


class TestILookupServiceContract:
    def test_cannot_instantiate_abstract_class(self):
        with pytest.raises(TypeError):
            ILookupService()

    def test_can_implement_interface(self):
        class MockLookupService(ILookupService):
            def build_lookup_index(self, lookup_df, key_columns):
                return {}

            def lookup(self, main_df, lookup_df, config):
                return main_df

        svc = MockLookupService()
        assert isinstance(svc, ILookupService)

    def test_incomplete_implementation_raises_type_error(self):
        with pytest.raises(TypeError):
            class Incomplete(ILookupService):
                def build_lookup_index(self, lookup_df, key_columns):
                    return {}
            Incomplete()

    def test_build_lookup_index_returns_dict(self):
        class MockLookupService(ILookupService):
            def build_lookup_index(self, lookup_df, key_columns):
                return {"key1": {"col": "val"}}

            def lookup(self, main_df, lookup_df, config):
                return main_df

        svc = MockLookupService()
        result = svc.build_lookup_index(None, ("id",))
        assert isinstance(result, dict)

    def test_lookup_returns_dataframe(self):
        class MockLookupService(ILookupService):
            def build_lookup_index(self, lookup_df, key_columns):
                return {}

            def lookup(self, main_df, lookup_df, config):
                return main_df

        svc = MockLookupService()
        df = pd.DataFrame({"id": [1, 2]})
        config = LookupConfig(
            lookup_key_columns=("id",),
            lookup_table_key_columns=("id",),
            return_columns=("salary",),
        )
        result = svc.lookup(df, df, config)
        assert result is df
