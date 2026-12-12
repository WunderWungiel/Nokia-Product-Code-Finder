import logging
import re
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

TYPE_RE = re.compile(r"[A-Z]{2,3}-[0-9]+")
FILENAME_RE = re.compile(r"^(.+)_([A-Z]{2,3}-[0-9]+)\.txt$")
ENTRY_RE = re.compile(r"^([0-9][0-9A-Z]{6})(?:[\s:_]+(.*))?$")


class CatalogError(ValueError):
    pass


@dataclass(frozen=True)
class Entry:
    code: str
    description: str


@dataclass(frozen=True)
class Section:
    title: str | None
    entries: tuple[Entry, ...]


@dataclass(frozen=True)
class Device:
    type_code: str
    model: str
    filename: str
    sections: tuple[Section, ...]

    @property
    def name(self) -> str:
        return "Nokia " + self.model

    @property
    def code_count(self) -> int:
        return sum(len(section.entries) for section in self.sections)


def parse_filename(filename: str) -> tuple[str, str] | None:
    match = FILENAME_RE.match(filename)
    if match is None:
        return None
    model = match.group(1).replace("_", " ")
    return model, match.group(2)


def parse_codes(text: str) -> tuple[Section, ...]:
    sections: list[Section] = []
    title: str | None = None
    entries: list[Entry] = []

    def flush() -> None:
        if entries:
            sections.append(Section(title, tuple(entries)))
            entries.clear()

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = ENTRY_RE.match(line)
        if match is not None:
            description = (match.group(2) or "").strip()
            entries.append(Entry(match.group(1), description))
        else:
            flush()
            title = line.rstrip(":").strip()

    flush()
    return tuple(sections)


def natural_key(text: str) -> tuple:
    parts = re.split(r"(\d+)", text.lower())
    return tuple((1, int(part)) if part.isdigit() else (0, part) for part in parts)


class Catalog:
    def __init__(self, devices: tuple[Device, ...]) -> None:
        self.devices = tuple(devices)
        self._by_type = {device.type_code.upper(): device for device in self.devices}

    def get(self, type_code: str) -> Device | None:
        return self._by_type.get(type_code.upper())

    def find_code(self, code: str) -> list[tuple[Device, Entry]]:
        code = code.upper()
        return [
            (device, entry)
            for device in self.devices
            for section in device.sections
            for entry in section.entries
            if entry.code == code
        ]

    @property
    def total_codes(self) -> int:
        return sum(device.code_count for device in self.devices)

    @classmethod
    def load(cls, directory: str | Path) -> "Catalog":
        directory = Path(directory)
        if not directory.is_dir():
            raise CatalogError(f"Device directory does not exist: {directory}")

        devices: list[Device] = []
        filenames: dict[str, str] = {}
        for path in sorted(directory.iterdir(), key=lambda item: item.name):
            if not path.is_file():
                continue
            parsed = parse_filename(path.name)
            if parsed is None:
                logger.warning("Skipping file that does not match the device naming convention: %s", path.name)
                continue
            model, type_code = parsed
            if type_code in filenames:
                raise CatalogError(
                    f"Duplicate type designator {type_code} in {filenames[type_code]} and {path.name}"
                )
            filenames[type_code] = path.name
            text = path.read_text(encoding="utf-8", errors="replace")
            devices.append(Device(type_code, model, path.name, parse_codes(text)))

        devices.sort(key=lambda device: (natural_key(device.model), device.type_code))
        return cls(tuple(devices))
