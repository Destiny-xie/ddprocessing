"""Compose the existing drillhole table builders."""

import pandas as pd

from app.ddprocessing.operators import (
    build_geological_event_table,
    build_geology_interval_table,
    build_hole_record_table,
    build_hole_structure_table,
    build_sample_assay_table,
    build_survey_record_table,
)
from app.ddprocessing.schemas.structured_tables import (
    FIXED_SCHEMAS,
    SAMPLE_ASSAY_BASE_FIELDS,
    check_business_key_uniqueness,
)

_BUILDERS = (
    ("hole_record", "hole_info", build_hole_record_table),
    ("survey_record", "survey", build_survey_record_table),
    ("geology_interval", "interval", build_geology_interval_table),
    ("sample_assay", "sample", build_sample_assay_table),
    ("hole_structure", "structure", build_hole_structure_table),
    ("geological_event", "event", build_geological_event_table),
)


def build_tables(rows: list[dict]) -> tuple[dict[str, pd.DataFrame], list[str]]:
    tables = {}
    warnings = []
    for name, record_type, build in _BUILDERS:
        table = build([row for row in rows if row["_record_type"] == record_type])
        base = SAMPLE_ASSAY_BASE_FIELDS if name == "sample_assay" else FIXED_SCHEMAS[name]
        additional = sorted(set(table.columns) - set(base))
        if additional and name != "sample_assay":
            warnings.append(f"{name} 包含未在 Schema 中定义的列 {additional}，已保留。")
        tables[name] = table.reindex(columns=[*base, *additional])
        warnings.extend(check_business_key_uniqueness(name, table))
    return tables, warnings
