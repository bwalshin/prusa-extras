"""Pure, defensive conversion of PrusaLink responses; no HA dependencies."""

from copy import deepcopy
from math import isfinite
from urllib.parse import urlsplit


def mapping(value):
    return value if isinstance(value, dict) else {}


def number(value):
    """Preserve genuine zero, but reject booleans, absent and invalid values."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        result = float(value)
    except ValueError, TypeError:
        return None
    return result if isfinite(result) else None


def normalize_host(value):
    """Accept local HTTP(S) hosts without credentials, paths or query strings."""
    value = value.strip().rstrip("/")
    if "://" not in value:
        value = "http://" + value
    parsed = urlsplit(value)
    if (
        parsed.scheme not in ("http", "https")
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Enter only the printer address, optionally with a port")
    _ = parsed.port  # Validate port syntax and range.
    return f"{parsed.scheme}://{parsed.netloc.lower()}"


def normalize_job(job, status):
    """Do not reuse a stale file after idle or mismatched-job responses."""
    job = mapping(job)
    printer_state = mapping(mapping(status).get("printer")).get("state")
    if not job or job.get("state") == "IDLE" or printer_state in ("IDLE", "READY"):
        return None
    status_id = mapping(mapping(status).get("job")).get("id")
    if status_id is not None and job.get("id") is not None and status_id != job["id"]:
        return None
    return job


def extract(job):
    """Extract values from one job response; estimates are whole-file estimates."""
    job = mapping(job)
    meta = mapping(mapping(job.get("file")).get("meta"))
    result = {}
    for key, source in {
        "filament_weight": "filament used [g]",
        "filament_length": "filament used [mm]",
        "filament_volume": "filament used [cm3]",
        "filament_cost": "filament cost",
        "estimated_duration": "estimated_print_time",
        "layer_height": "layer_height",
        "brim_width": "brim_width",
        "max_print_height": "max_layer_z",
    }.items():
        result[key] = number(meta.get(source))
    if result["filament_length"] is not None:
        result["filament_length"] /= 1000  # mm -> m
    for key in ("time_printing", "time_remaining"):
        result[key] = number(job.get(key))
    if result["estimated_duration"] is None:
        # Older servers may only return the human-readable estimate.
        import re

        text = meta.get("estimated printing time (normal mode)", "")
        if isinstance(text, str) and re.fullmatch(r"\s*(?:\d+\s*[dhms]\s*)+", text):
            result["estimated_duration"] = sum(
                int(n) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[unit]
                for n, unit in re.findall(r"(\d+)\s*([dhms])", text)
            )
    infill = meta.get("fill_density")
    result["infill"] = number(infill.strip().removesuffix("%") if isinstance(infill, str) else infill)
    filament = meta.get("filament_type")
    result["filament_type"] = filament if isinstance(filament, str) and filament else None
    for key, value in (
        ("ironing", meta.get("ironing")),
        ("inaccurate_estimates", job.get("inaccurate_estimates")),
    ):
        result[key] = bool(value) if isinstance(value, (bool, int)) and value in (0, 1) else None
    return result


def job_attributes(job):
    """Keep per-tool metadata, slicer settings and file references inspectable."""
    job = mapping(job)
    file = mapping(job.get("file"))
    return deepcopy(
        {
            "job_id": job.get("id"),
            "job_state": job.get("state"),
            "filename": file.get("display_name") or file.get("name"),
            "path": file.get("path"),
            "display_path": file.get("display_path"),
            "file_size_bytes": file.get("size"),
            "modified_timestamp": file.get("m_timestamp"),
            "references": mapping(file.get("refs")),
            "slicer_metadata": mapping(file.get("meta")),
            "estimate_basis": "Whole sliced file; not measured spool consumption",
        }
    )


def storages(status):
    """RPi PrusaLink returns an array; other versions may return one object."""
    value = mapping(status).get("storage", [])
    if isinstance(value, dict):
        value = [value]
    if not isinstance(value, list):
        return {}
    return {
        item["path"]: item for item in value if isinstance(item, dict) and isinstance(item.get("path"), str)
    }


def storage_token(path):
    """Collision-free IDs for storage paths, stable when display names change."""
    return path.encode("utf-8").hex()


def redact(value):
    """Redact identifiers and file metadata from diagnostic downloads."""
    private = {
        "serial",
        "hostname",
        "host",
        "name",
        "location",
        "port",
        "id",
        "path",
        "display_path",
        "filename",
        "display_name",
        "refs",
        "file",
        "password",
        "username",
        "references",
        "message",
    }
    if isinstance(value, dict):
        return {key: "**REDACTED**" if key in private else redact(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value
