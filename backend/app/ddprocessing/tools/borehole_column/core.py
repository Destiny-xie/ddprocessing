"""Prepare the column data and record the exact source table versions."""

from app.ddprocessing.schemas.borehole_column import BoreholeColumn, BoreholeColumnRequest

UNAVAILABLE_FIELDS = ["core_angle", "depth_check", "engineering_signatures"]


def build_payload(request: BoreholeColumnRequest, profile: BoreholeColumn, sources: dict) -> dict:
    data = profile.model_dump(mode="json")
    return {
        "schema_version": 1,
        "status": "partial" if profile.diagnostics else "completed",
        "dataset_id": request.dataset_id,
        "hole_id": request.hole_id,
        "parameters": {"elements": profile.elements, "output_format": request.output_format},
        "sources": sources,
        "coverage": {table: len(data[table]) for table in sources if table != "hole_record"},
        "summary": {"total_depth": profile.collar.total_depth, "plot_depth": profile.plot_depth},
        "unavailable_fields": list(UNAVAILABLE_FIELDS),
        "diagnostics": data.pop("diagnostics"),
        "data": data,
    }
