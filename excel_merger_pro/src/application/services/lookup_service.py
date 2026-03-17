# File: src/application/services/lookup_service.py
"""
LookupService - VLOOKUP/XLOOKUP implementation

Performs hash-based lookup between two DataFrames.
"""

from src.application.interfaces import ILookupService
from src.domain.processing_options import LookupConfig


class LookupService(ILookupService):
    """Concrete implementation of ILookupService using hash-based lookup."""

    def __init__(self, logger=None):
        self.logger = logger

    def build_lookup_index(self, lookup_df, key_columns: tuple) -> dict:
        """
        Build hash index from lookup DataFrame.
        key_value → row_dict (first occurrence wins for duplicate keys)
        """
        index = {}
        for _, row in lookup_df.iterrows():
            if len(key_columns) == 1:
                key = str(row[key_columns[0]])
            else:
                key = tuple(str(row[col]) for col in key_columns)
            if key not in index:  # keep first occurrence
                index[key] = row.to_dict()
        return index

    def lookup(self, main_df, lookup_df, config: LookupConfig):
        """
        Perform lookup and return enriched DataFrame.
        
        - Adds return_columns from lookup_df to main_df based on key match
        - Unmatched rows get config.not_found_value (None = NaN)
        - Supports output_column_names for renaming
        - Original columns are preserved unchanged
        """
        import pandas as pd

        # Build index from lookup table
        index = self.build_lookup_index(lookup_df, config.lookup_table_key_columns)

        # Determine output column names
        col_names = config.output_column_names or {}

        # Initialize result columns with not_found_value using object dtype to support mixed types
        result_df = main_df.copy()
        for col in config.return_columns:
            out_name = col_names.get(col, col)
            result_df[out_name] = pd.Series(
                [config.not_found_value] * len(result_df),
                index=result_df.index,
                dtype=object
            )

        found_count = 0
        not_found_count = 0

        for idx, row in result_df.iterrows():
            # Build lookup key from main df
            if len(config.lookup_key_columns) == 1:
                key = str(row[config.lookup_key_columns[0]])
            else:
                key = tuple(str(row[col]) for col in config.lookup_key_columns)

            if key in index:
                found_count += 1
                for col in config.return_columns:
                    out_name = col_names.get(col, col)
                    result_df.at[idx, out_name] = index[key].get(col, config.not_found_value)
            else:
                not_found_count += 1

        if self.logger:
            total = len(result_df)
            self.logger.info(
                f"Lookup complete: {found_count}/{total} rows matched "
                f"({not_found_count} not found)"
            )

        return result_df
