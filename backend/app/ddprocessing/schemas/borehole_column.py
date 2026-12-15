"""Request and drawing data for one measured-depth borehole column."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, StringConstraints, field_validator

NonBlank = Annotated[str, StringConstraints(pattern=r"\S")]


class BoreholeColumnRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    hole_id: NonBlank
    dataset_id: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]+$")] | None = None
    elements: list[NonBlank] | None = None
    output_format: Literal["svg", "json"] = "svg"

    @field_validator("elements")
    @classmethod
    def unique_elements(cls, value: list[str] | None) -> list[str] | None:
        if value is not None and len(value) != len(set(value)):
            raise ValueError("元素列不能重复。")
        return value


class ColumnCollar(BaseModel):
    row_id: str
    hole_id: str
    total_depth: FiniteFloat
    x: FiniteFloat | None = None
    y: FiniteFloat | None = None
    z: FiniteFloat | None = None
    exploration_line: str | None = None
    open_date: str | None = None
    close_date: str | None = None
    dip: FiniteFloat | None = None
    azimuth: FiniteFloat | None = None


class ColumnInterval(BaseModel):
    row_id: str
    from_depth: FiniteFloat
    to_depth: FiniteFloat
    lane: int = 0


class ColumnGeology(ColumnInterval):
    layer_no: str | None
    rock_name: str | None
    description: str | None
    thickness: FiniteFloat | None
    recovery: FiniteFloat | None


class ColumnSample(ColumnInterval):
    sample_no: str | None
    sample_length: FiniteFloat | None
    core_length: FiniteFloat | None
    recovery: FiniteFloat | None
    assays: dict[str, str | None]


class ColumnSurvey(ColumnInterval):
    inclination: FiniteFloat | None
    azimuth: FiniteFloat | None


class ColumnStructure(ColumnInterval):
    diameter: FiniteFloat | None
    type: str | None
    remark: str | None


class ColumnDiagnostic(BaseModel):
    code: Literal[
        "missing_table", "empty_track", "invalid_interval", "invalid_row_id",
        "missing_values", "overlapping_intervals", "beyond_total_depth", "missing_elements",
    ]
    table: str
    row_ids: list[str] = Field(default_factory=list)
    fields: list[str] = Field(default_factory=list)
    count: int = 0


class BoreholeColumn(BaseModel):
    collar: ColumnCollar
    plot_depth: FiniteFloat
    elements: list[str]
    geology_interval: list[ColumnGeology]
    sample_assay: list[ColumnSample]
    survey_record: list[ColumnSurvey]
    hole_structure: list[ColumnStructure]
    diagnostics: list[ColumnDiagnostic]
