"""
split_dataframe — 按 row_ids 拆分 DataFrame 通用 Operator

按 row_ids 列表将 DataFrame 拆分为 clean 和 quarantine 两部分。
合并 repair.py 中的 split_df_by_user_selection 和 dataset_repository.py 中的 split_dataset_by_row_ids。

Input:
    df: DataFrame — 待拆分的 DataFrame（需包含 row_id 列）
    row_ids: list[str] — 要隔离的 row_id 列表

Output:
    tuple[DataFrame, DataFrame] — (clean_df, quarantine_df)
        clean_df: 不含选中行的干净数据
        quarantine_df: 仅含选中行的隔离数据

依赖: pandas
"""

import pandas as pd


def split_dataframe(df: pd.DataFrame, row_ids: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """按 row_ids 将 DataFrame 拆分为 clean 和 quarantine 两部分。

    Args:
        df: 待拆分的 DataFrame（需包含 row_id 列）
        row_ids: 用户选择隔离的 row_id 列表

    Returns:
        (clean_df, quarantine_df): clean_df 不含选中的行，quarantine_df 仅含选中的行

    Raises:
        ValueError: 当 DataFrame 缺少 row_id 列时
    """
    if "row_id" not in df.columns:
        raise ValueError("DataFrame 缺少 row_id 列，请先调用 ensure_row_ids")

    row_ids_set = set(row_ids)
    mask = df["row_id"].isin(row_ids_set)
    clean_df = df[~mask].copy()
    quarantine_df = df[mask].copy()
    return clean_df, quarantine_df
