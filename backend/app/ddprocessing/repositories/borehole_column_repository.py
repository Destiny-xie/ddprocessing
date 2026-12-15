"""Atomically publish one generated chart and identify its exact bytes."""

from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from app.ddprocessing.repositories._scope import repository_path

_ARTIFACTS_DIR = Path(".deer-flow/ddprocessing/artifacts")


def save_borehole_column(content: str, format_name: str, output_dir: Path | None = None) -> dict:
    if format_name not in {"svg", "json"}:
        raise ValueError("柱状图成果只支持 SVG 或 JSON。")
    artifact_id = f"borehole_column_{uuid4().hex}"
    filename = f"{artifact_id}.{format_name}"
    encoded = content.encode("utf-8")
    directory = repository_path(_ARTIFACTS_DIR) if output_dir is None else output_dir
    directory.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="wb", dir=directory, prefix=".borehole_column_", delete=False) as temporary:
        temporary_path = Path(temporary.name)
        try:
            temporary.write(encoded)
            temporary.close()
            temporary_path.replace(directory / filename)
        finally:
            temporary_path.unlink(missing_ok=True)
    return {
        "artifact_id": artifact_id,
        "path": f"artifacts/{filename}" if output_dir is None else filename,
        "media_type": "image/svg+xml" if format_name == "svg" else "application/json",
        "sha256": sha256(encoded).hexdigest(),
    }
