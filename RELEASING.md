# Publishing and maintaining Prusa Extras

Intended repository: **bwalshin/prusa-extras**, public, default branch **main**.
Description: **Extra PrusaLink sensors, print history, lifecycle events and file metadata for Home Assistant.**
Suggested topics: **home-assistant**, **hacs**, **prusa**, **prusalink**, **3d-printing**.

## Initial publication

1. Create an empty public GitHub repository named **prusa-extras** under
   **bwalshin**. Do not initialize it with a README, license or gitignore; this
   prepared project contains all three.
2. Push the prepared source to main. Enable GitHub Actions if prompted.
3. Inspect the **Validate** workflow. It runs tests, source checks, a package build,
   Home Assistant hassfest and the HACS validator. The remote HACS check may need
   repository metadata/topics and the first published release to exist.
4. The first main push at manifest version **0.4.1** bootstraps the first release
   after tests and hassfest pass. The **Publish release** workflow builds
   **prusa_extras.zip** and creates the tag and full GitHub release with that asset.
   A tag by itself is not a HACS release.
5. Check the released asset and Validate results. If any remote-only validation
   needs correction, fix it on main and publish the next patch version.
6. Add the public repository to HACS as category Integration, download, and
   restart Home Assistant. Keep existing live/demo entries and saved history.

## Subsequent releases

1. Make the change, update the manifest version and changelog, and merge to main.
2. Let all Validate jobs pass.
3. Create and push a tag matching the manifest, for example **v0.4.2**.
4. The Publish release workflow creates the GitHub release and uploads the ZIP.
   HACS detects the new release for users to download in its UI.

After the one-time 0.4.1 bootstrap, publishing requires a version tag or a manual
Run workflow action on Publish release. Existing releases are never overwritten.
There is no scheduled publishing or automatic version bump.

## Local validation

Use Python 3.14.2+ and install requirements-dev.txt, then run:

    ruff check .
    ruff format --check .
    python -m pytest -q
    python scripts/build_release.py --tag v0.4.1

The release ZIP contains integration files at its root. HACS installs those
files into **custom_components/prusa_extras**. Do not replace it with a ZIP that
contains a second custom_components/prusa_extras prefix.

## Validation status of this prepared source

Local runtime and release-packaging tests are recorded in TEST_RESULTS.md.
GitHub-hosted HACS/hassfest jobs cannot be confirmed until this source is pushed
to an actual repository. The physical printer's live print-cycle check remains
pending; storage browsing was confirmed working by the user.

