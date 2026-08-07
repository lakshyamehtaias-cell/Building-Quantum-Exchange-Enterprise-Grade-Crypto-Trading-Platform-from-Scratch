import pandas as pd
import pytest
from afterday_bi.query_engine.editor import QueryTransformer, DataProfiler

def test_query_transformations():
    df = pd.DataFrame({
        "Name": ["Alice Smith", "Bob Jones", "Charlie Brown"],
        "Sales": [100.0, 200.0, None],
        "Region": ["North", "North", "South"]
    })

    # 1. Rename
    df_renamed = QueryTransformer.rename_column(df, "Name", "FullName")
    assert "FullName" in df_renamed.columns

    # 2. Split
    df_split = QueryTransformer.split_column(df_renamed, "FullName", " ")
    assert "FullName_1" in df_split.columns
    assert df_split.loc[0, "FullName_1"] == "Alice"

    # 3. Filter
    df_filtered = QueryTransformer.filter_query(df, "Sales", ">", 150)
    assert len(df_filtered) == 1
    assert df_filtered.iloc[0]["Name"] == "Bob Jones"

    # 4. Fill down / Fill up
    df_fill = QueryTransformer.fill_down(df, "Sales")
    assert df_fill.loc[2, "Sales"] == 200.0

def test_data_profiler():
    df = pd.DataFrame({
        "A": [1, 2, None, 2, 5],
        "B": ["apple", "banana", "apple", "cherry", "banana"]
    })
    profile = DataProfiler.profile_dataframe(df)

    assert profile["A"]["empty"] == 1
    assert profile["A"]["distinct"] == 3
    assert profile["B"]["distribution"]["apple"] == 2

def test_fuzzy_matching():
    df_l = pd.DataFrame({"ID": [1, 2], "Comp": ["Microsof Corp", "Apple Inc."]})
    df_r = pd.DataFrame({"Actual": ["Microsoft Corporation", "Apple Inc", "Google LLC"]})

    merged = QueryTransformer.fuzzy_match_merge(df_l, df_r, "Comp", "Actual", threshold=0.6)
    assert merged.iloc[0]["Actual"] == "Microsoft Corporation"
    assert merged.iloc[1]["Actual"] == "Apple Inc"
