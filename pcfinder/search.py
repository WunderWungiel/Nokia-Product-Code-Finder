import re
from dataclasses import dataclass
from typing import Literal

from pcfinder.catalog import Catalog, Device, Entry, natural_key

MAX_QUERY = 64

TYPE_QUERY_RE = re.compile(r"^(?:nokia\s*)?([a-z]{2,3})\s*-?\s*(\d+)$", re.IGNORECASE)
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


def compact(text: str) -> str:
    text = re.sub(r"^nokia\b", "", text.lower())
    return re.sub(r"[^a-z0-9+]", "", text)


@dataclass(frozen=True)
class Results:
    kind: Literal["type", "code", "model", "empty"]
    query: str
    devices: tuple[Device, ...] = ()
    codes: tuple[tuple[Device, Entry], ...] = ()


def _score(cq: str, model: str) -> int:
    words = model.replace("(", " ").replace(")", " ").split()
    base = [VARIANT_RE.sub("", word) for word in words]
    if cq == compact(model):
        return 4
    if cq == compact(" ".join(base)):
        return 3
    for sequence in (words, base):
        for start in range(len(sequence)):
            for end in range(start + 1, len(sequence) + 1):
                if cq == compact(" ".join(sequence[start:end])):
                    return 2
    if len(cq) >= 3 and cq in compact(model):
        return 1
    return 0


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
        return Results("code", q, codes=tuple(catalog.find_code(code)))

    cq = compact(q)
    if not cq:
        return Results("model", q)

    scored = [(score, device) for device in catalog.devices if (score := _score(cq, device.model)) > 0]
    scored.sort(key=lambda item: (-item[0], natural_key(item[1].model), item[1].type_code))
    return Results("model", q, devices=tuple(device for _, device in scored))
