"""HACS distribution must include assets without source-repository clutter."""

import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from scripts.build_release import build_release

ROOT = Path(__file__).parents[1]


def test_hacs_archive_contents_and_reproducibility(tmp_path):
    version = json.loads((ROOT / "custom_components/prusa_extras/manifest.json").read_text())["version"]
    first = build_release(ROOT, tmp_path / "one.zip", "v" + version)
    second = build_release(ROOT, tmp_path / "two.zip", version)
    assert hashlib.sha256(first.read_bytes()).digest() == hashlib.sha256(second.read_bytes()).digest()
    with zipfile.ZipFile(first) as archive:
        names = archive.namelist()
        assert "__init__.py" in names
        assert "manifest.json" in names
        assert "LICENSE" in names
        assert "brand/icon.png" in names
        assert "demo_data.json" in names
        assert "translations/en.json" in names
        assert not any(name.startswith(("custom_components/", "tests/", ".github/")) for name in names)
        assert not any("__pycache__" in name or name.endswith(".pyc") for name in names)


def test_release_tag_mismatch_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="tag"):
        build_release(ROOT, tmp_path / "bad.zip", "v999.0.0")
    assert not (tmp_path / "bad.zip").exists()
