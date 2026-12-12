import re
from dataclasses import dataclass
from typing import Literal

from pcfinder.catalog import Catalog, Device, natural_key

MAX_QUERY = 64

# The separator may be "-", "_" or an en dash, which often comes along when pasting from websites.
TYPE_QUERY_RE = re.compile(r"^(?:nokia\s*)?([a-z]{2,3})\s*[-_\u2013]?\s*(\d+)$", re.IGNORECASE)
CODE_QUERY_RE = re.compile(r"^0[0-9A-Z]{6}$")
VARIANT_RE = re.compile(r"-\d+(\.\d+)?$")


def normalize_type(query: str) -> str | None:
    match = TYPE_QUERY_RE.match(query.strip())
    if match is None:
        return None
    return f"{match.group(1).upper()}-{match.group(2)}"


def normalize_code(query: str) -> str | None:
    query = re.sub(r"\s+", "", query).upper()
    if CODE_QUERY_RE.match(query) is None:
        return None
    return query


def compact(text: str, keep_hyphens: bool = True) -> str:
    """Lowercase, drop a leading "nokia" and keep only letters, digits, "+" and (by default) inner hyphens.

    Hyphens are kept so that "N9-00" and "N900" stay different models.
    """
    text = re.sub(r"^nokia\b", "", text.lower())
    if not keep_hyphens:
        return re.sub(r"[^a-z0-9+]", "", text)
    text = re.sub(r"[^a-z0-9+-]", "", text)
    return re.sub(r"-+", "-", text).strip("-")


@dataclass(frozen=True)
class Results:
    kind: Literal["type", "code", "model", "empty"]
    query: str
    devices: tuple[Device, ...] = ()
    # For a code lookup: each matching device once, with the code's unique descriptions in file order.
    codes: tuple[tuple[Device, tuple[str, ...]], ...] = ()


def _score(cq: str, model: str, keep_hyphens: bool) -> int:
    def c(text: str) -> str:
        return compact(text, keep_hyphens)

    words = model.replace("(", " ").replace(")", " ").split()
    base = [VARIANT_RE.sub("", word) for word in words]
    if cq == c(model):
        return 4
    if cq == c(" ".join(base)):
        return 3
    for sequence in (words, base):
        for start in range(len(sequence)):
            for end in range(start + 1, len(sequence) + 1):
                if cq == c(" ".join(sequence[start:end])):
                    return 2
    if len(cq) >= 3 and cq in c(model):
        return 1
    return 0


def _rank(catalog: Catalog, q: str, keep_hyphens: bool) -> tuple[Device, ...]:
    cq = compact(q, keep_hyphens)
    if not cq:
        return ()
    scored = [
        (score, device) for device in catalog.devices
        if (score := _score(cq, device.model, keep_hyphens)) > 0
    ]
    scored.sort(key=lambda item: (-item[0], natural_key(item[1].model), item[1].type_code))
    return tuple(device for _, device in scored)


def search(catalog: Catalog, query: str) -> Results:
    q = query[:MAX_QUERY].strip()
    if not q:
        return Results("empty", q)

    type_code = normalize_type(q)
    if type_code is not None:
        device = catalog.get(type_code)
        devices = (device,) if device is not None else ()
        return Results("type", q, devices=devices)

    code = normalize_code(q)
    if code is not None:
        grouped: dict[str, tuple[Device, list[str]]] = {}   # keyed by type, in catalog order
        for device, entry in catalog.find_code(code):
            descriptions = grouped.setdefault(device.type_code, (device, []))[1]
            if entry.description and entry.description not in descriptions:
                descriptions.append(entry.description)
        return Results("code", code, codes=tuple((device, tuple(d)) for device, d in grouped.values()))

    # Hyphens first, so "N900" and "N9-00" don't match each other. Only when that finds
    # nothing, match again without hyphens, so "c102i" or "Lumia-920" still work.
    devices = _rank(catalog, q, keep_hyphens=True) or _rank(catalog, q, keep_hyphens=False)
    return Results("model", q, devices=devices)
