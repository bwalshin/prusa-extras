"""Create the integration-only ZIP expected by HACS zip_release installs."""

import argparse
import json
import zipfile
from pathlib import Path


def build_release(repo, output, tag=None):
    repo, output = Path(repo), Path(output)
    hacs = json.loads((repo / "hacs.json").read_text())
    component = repo / "custom_components/prusa_extras"
    manifest = json.loads((component / "manifest.json").read_text())
    if tag is not None and tag.removeprefix("v") != manifest["version"]:
        raise ValueError("Release tag does not match manifest version")
    if hacs.get("filename") != "prusa_extras.zip" or not hacs.get("zip_release"):
        raise ValueError("Unexpected HACS release configuration")
    if manifest.get("domain") != "prusa_extras":
        raise ValueError("Unexpected integration domain")
    for path in ("__init__.py", "manifest.json", "brand/icon.png", "demo_data.json", "translations/en.json"):
        if not (component / path).is_file():
            raise ValueError(f"Missing runtime asset: {path}")
    files = sorted(
        path
        for path in component.rglob("*")
        if path.is_file()
        and not any(
            part.startswith(".") or part == "__pycache__" for part in path.relative_to(component).parts
        )
        and path.suffix != ".pyc"
    )
    if any(path.is_symlink() for path in files):
        raise ValueError("Symlinks are not supported in release assets")
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            entry = zipfile.ZipInfo(path.relative_to(component).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, path.read_bytes())
        license_entry = zipfile.ZipInfo("LICENSE", date_time=(1980, 1, 1, 0, 0, 0))
        license_entry.compress_type = zipfile.ZIP_DEFLATED
        license_entry.external_attr = 0o100644 << 16
        archive.writestr(license_entry, (repo / "LICENSE").read_bytes())
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise ValueError("ZIP validation failed")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, default=Path("dist/prusa_extras.zip"))
    parser.add_argument("--tag", help="Expected release tag, for example v0.4.1")
    args = parser.parse_args()
    print(build_release(args.repo, args.output, args.tag))


if __name__ == "__main__":
    main()
