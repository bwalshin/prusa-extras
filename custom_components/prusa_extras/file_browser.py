"""On-demand, read-only file metadata browsing through the Prusa v1 API."""

import asyncio
import json
import re
from copy import deepcopy
from urllib.parse import quote

import probatio
from homeassistant.util import dt as dt_util
from httpx import HTTPError
from pyprusalink.types import PrusaLinkError

from .const import CONF_DEMO
from .data import extract

PAGE_SIZE = 50
MAX_JSON_BYTES = 2 * 1024 * 1024


def metadata_path(storage, parts=()):
    alias = storage.strip("/")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", alias):
        raise ValueError("Invalid storage path")
    if any(
        not isinstance(p, str) or p in ("", ".", "..") or "/" in p or "\\" in p or "\0" in p for p in parts
    ):
        raise ValueError("Invalid file path")
    if parts and parts[-1] == "raw":
        raise ValueError("Raw downloads are not used for metadata browsing")
    return "/api/v1/files/" + quote(alias, safe="") + "/" + "/".join(quote(p, safe="") for p in parts)


def demo_file(storage, parts, sample):
    if storage == "/sdcard":
        if parts:
            raise ValueError("Demo file not found")
        return {"type": "FOLDER", "name": "SD card", "children": []}
    if storage != "/local":
        raise ValueError("Demo storage not found")
    if not parts:
        return {
            "type": "FOLDER",
            "name": "Demo local",
            "children": [
                {"type": "FOLDER", "name": "Samples"},
                {"type": "PRINT_FILE", "name": "Calibration Cube.gcode", "size": 42000},
            ],
        }
    if parts == ("Samples",):
        return {
            "type": "FOLDER",
            "name": "Samples",
            "children": [
                {"type": "PRINT_FILE", "name": "Example Frame.gcode", "size": 11454867},
            ],
        }
    if parts not in (("Calibration Cube.gcode",), ("Samples", "Example Frame.gcode")):
        raise ValueError("Demo file not found")
    file = deepcopy(sample["job"]["file"])
    file.update(
        name=parts[-1],
        display_name=parts[-1],
        type="PRINT_FILE",
        read_only=False,
        path="/" + "/".join(parts),
        display_path="/" + "/".join(parts),
        refs={"download": None, "thumbnail": None, "icon": None},
    )
    if len(parts) == 1:
        file["size"] = 42000
        file["meta"].update(
            {
                "filament used [g]": 12.5,
                "filament used [mm]": 4200,
                "estimated_print_time": 1800,
                "estimated printing time (normal mode)": "30m",
                "filament used [g] per tool": [12.5],
                "filament used [mm] per tool": [4200],
                "filament used [cm3]": 10.1,
                "filament used [cm3] per tool": [10.1],
                "filament cost": 0.31,
                "filament cost per tool": [0.31],
            }
        )
    return file


class MetadataBrowser:
    def __init__(self, coordinator):
        self.coordinator = coordinator
        self.storage = None
        self.parts = ()
        self.items = []
        self.page = 0
        self.location = "Storage"
        self.detail = None

    @property
    def demo(self):
        return bool(self.coordinator.config_entry.data.get(CONF_DEMO))

    async def storages(self):
        async with asyncio.timeout(15):
            values = (
                [
                    {"path": "/local", "name": "Demo local", "available": True},
                    {"path": "/sdcard", "name": "Demo SD card", "available": True},
                ]
                if self.demo
                else await self.coordinator.api.get_storage()
            )
        if not isinstance(values, list):
            raise TypeError("Invalid storage response")
        self.storage = None
        self.parts, self.page = (), 0
        self.items = [
            dict(item)
            for item in values
            if isinstance(item, dict)
            and isinstance(item.get("path"), str)
            and item.get("available") is not False
        ]
        for item in self.items:
            metadata_path(item["path"])
        self.location = "Storage"

    async def _read(self, parts):
        path = metadata_path(self.storage, parts)
        if self.demo:
            return demo_file(self.storage, parts, self.coordinator.sample)
        async with asyncio.timeout(15):
            async with self.coordinator.api.client.request("GET", path) as response:
                if len(response.content) > MAX_JSON_BYTES:
                    raise ValueError("Metadata response too large")
                result = response.json()
        if not isinstance(result, dict):
            raise TypeError("Invalid file metadata response")
        return result

    async def folder(self, parts):
        result = await self._read(parts)
        children = result.get("children", [])
        if not isinstance(children, list) or str(result.get("type", "FOLDER")).upper() != "FOLDER":
            raise ValueError("Not a folder response")
        self.parts, self.page = tuple(parts), 0
        self.items = sorted(
            (dict(item) for item in children if isinstance(item, dict) and isinstance(item.get("name"), str)),
            key=lambda item: (str(item.get("type", "")).upper() != "FOLDER", item["name"].casefold()),
        )
        self.location = self.storage + "/" + "/".join(parts)

    def choices(self):
        start = self.page * PAGE_SIZE
        result = {}
        for index, item in enumerate(self.items[start : start + PAGE_SIZE], start):
            if self.storage is None:
                label = f"{item.get('name') or item['path']} ({item['path']})"
            else:
                label = ("Folder: " if str(item.get("type")).upper() == "FOLDER" else "File: ") + (
                    item.get("display_name") or item["name"]
                )
            result[f"item_{index}"] = label
        if start:
            result["previous"] = "Previous page"
        if start + PAGE_SIZE < len(self.items):
            result["next"] = "Next page"
        if self.storage:
            if self.parts:
                result["parent"] = "Parent folder"
            result["storages"] = "Change storage"
        result.update(refresh="Refresh", close="Close browser")
        return result

    async def choose(self, choice):
        if choice not in self.choices():
            raise ValueError("Invalid browser selection")
        if choice == "next":
            self.page += 1
        elif choice == "previous":
            self.page -= 1
        elif choice == "parent":
            await self.folder(self.parts[:-1])
        elif choice == "storages" or choice == "refresh" and self.storage is None:
            await self.storages()
        elif choice == "refresh":
            await self.folder(self.parts)
        elif choice.startswith("item_"):
            item = self.items[int(choice[5:])]
            if self.storage is None:
                previous = self.storage
                self.storage = item["path"]
                try:
                    await self.folder(())
                except BaseException:
                    self.storage = previous
                    raise
            elif str(item.get("type", "")).upper() == "FOLDER":
                await self.folder((*self.parts, item["name"]))
            else:
                parts = (*self.parts, item["name"])
                detail = await self._read(parts)
                if str(detail.get("type", "")).upper() == "FOLDER":
                    raise ValueError("Expected file, received folder")
                self.detail = {
                    "file": detail,
                    "storage": self.storage,
                    "path": "/" + "/".join(parts),
                    "inspected_at": dt_util.utcnow().isoformat(),
                }
                self.coordinator.async_select_file(self.detail)
                return "detail"
        return "files"

    def detail_text(self):
        detail = self.detail or {}
        display = {
            "storage": detail.get("storage"),
            "path": detail.get("path"),
            "summary": extract({"file": detail.get("file")}),
            "file": detail.get("file"),
        }
        body = json.dumps(display, indent=2, ensure_ascii=False).replace("```", "` ` `")
        if len(body) > 12000:
            body = body[:12000] + "\n… Full response is available on the File metadata sensor."
        return "```json\n" + body + "\n```"


class FileBrowserFlow:
    """Read-only options steps; browsing never saves or replaces entry options."""

    async def async_step_files(self, user_input=None):
        errors = {}
        try:
            if not hasattr(self, "_browser"):
                coordinator = getattr(self.config_entry, "runtime_data", None)
                if coordinator is None:
                    return self.async_abort(reason="printer_unavailable")
                self._browser = MetadataBrowser(coordinator)
                await self._browser.storages()
            elif user_input is not None:
                choice = user_input["selection"]
                if choice == "close":
                    return self.async_abort(reason="browser_closed")
                if await self._browser.choose(choice) == "detail":
                    return await self.async_step_file_details()
        except PrusaLinkError, HTTPError, TimeoutError, OSError, ValueError, TypeError, KeyError:
            errors["base"] = "cannot_browse"
        browser = self._browser
        choices = browser.choices()
        return self.async_show_form(
            step_id="files",
            data_schema=probatio.Schema(
                {
                    probatio.Required("selection"): probatio.In(choices),
                }
            ),
            errors=errors,
            description_placeholders={"location": browser.location, "count": str(len(browser.items))},
        )

    async def async_step_file_details(self, user_input=None):
        if user_input is not None:
            if user_input["selection"] == "close":
                return self.async_abort(reason="browser_closed")
            return await self.async_step_files()
        return self.async_show_form(
            step_id="file_details",
            data_schema=probatio.Schema(
                {
                    probatio.Required("selection"): probatio.In(
                        {"back": "Back to files", "close": "Close browser"}
                    ),
                }
            ),
            description_placeholders={"details": self._browser.detail_text()},
        )
