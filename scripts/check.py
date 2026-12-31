"""Validate the v2 marketplace and its generated filename alias, offline only.

``python scripts/check.py --sync`` regenerates registry.json from extensions.json.
``python scripts/check.py`` checks both; it never downloads or publishes anything.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "extensions.json"
ALIAS = ROOT / "registry.json"
SCHEMA = 2
ID = re.compile(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+")
VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
HOMEPAGE = re.compile(r"https://github\.com/[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+")
MAX_ID_BYTES = 128
REQUIRED = (
    "id", "name", "author", "description", "homepage", "packageUrl",
    "latestVersion", "minHostVersion", "updateFeedUrl",
)


def unique_object(items: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject duplicate keys rather than silently accepting the last occurrence."""
    result: dict[str, Any] = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def load(content: bytes) -> Any:
    return json.loads(content.decode("utf-8"), object_pairs_hook=unique_object)


def non_empty_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def localized_text(value: Any) -> bool:
    if isinstance(value, dict):
        return bool(value) and all(non_empty_text(key) and non_empty_text(text) for key, text in value.items())
    return non_empty_text(value)


def version_parts(value: Any) -> tuple[int, ...] | None:
    if isinstance(value, str) and VERSION.fullmatch(value):
        return tuple(map(int, value.split(".")))
    return None


def check_entry(entry: dict[str, Any]) -> list[str]:
    problems = [f"`{field}` is required" for field in REQUIRED if field not in entry]
    problems.extend(f"unknown field `{field}`" for field in sorted(set(entry) - set(REQUIRED)))
    id_ = entry.get("id")
    valid_id = isinstance(id_, str) and bool(ID.fullmatch(id_)) and len(id_.encode()) <= MAX_ID_BYTES
    if not valid_id:
        problems.append("`id` must be a reverse-DNS extension id (max 128 bytes)")
    if not non_empty_text(entry.get("author")):
        problems.append("`author` must be non-empty text")
    if not localized_text(entry.get("name")):
        problems.append("`name` must be non-empty text or a non-empty language map")
    description = entry.get("description")
    if not isinstance(description, dict) or not localized_text(description) or not {"en", "zh"} <= description.keys():
        problems.append("`description` must include non-empty `en` and `zh` text")
    elif "0.4.80" in description["en"] or "0.4.80" in description["zh"]:
        problems.append("`description` still contains the legacy 0.4.80 requirement")
    homepage = entry.get("homepage")
    valid_homepage = isinstance(homepage, str) and bool(HOMEPAGE.fullmatch(homepage)) and homepage.rsplit("/", 1)[-1] not in {".", ".."}
    if not valid_homepage:
        problems.append("`homepage` must be the canonical HTTPS GitHub repository URL")
    version = entry.get("latestVersion")
    if version_parts(version) is None:
        problems.append("`latestVersion` must be a stable MAJOR.MINOR.PATCH version")
    host_version = version_parts(entry.get("minHostVersion"))
    if host_version is None or host_version < (0, 5, 0):
        problems.append("`minHostVersion` must be a stable version >= 0.5.0")
    if valid_homepage and valid_id and version_parts(version) is not None:
        expected = f"{homepage}/releases/download/v{version}/{id_}-{version}.zip"
        if entry.get("packageUrl") != expected:
            problems.append(f"`packageUrl` must be the exact versioned ZIP URL: {expected}")
    if valid_homepage and entry.get("updateFeedUrl") != f"{homepage}/releases/latest/download/latest.json":
        problems.append("`updateFeedUrl` must name the repository's stable latest.json feed (metadata only)")
    return problems


def check(document: Any) -> list[str]:
    if not isinstance(document, dict):
        return ["the registry must be an object"]
    problems = [f"unknown registry field `{field}`" for field in sorted(set(document) - {"schema", "extensions"})]
    if type(document.get("schema")) is not int or document["schema"] != SCHEMA:
        problems.append(f"`schema` must be {SCHEMA}")
    entries = document.get("extensions")
    if not isinstance(entries, list) or not entries:
        return [*problems, "`extensions` must be a non-empty list"]
    ids = []
    for index, entry in enumerate(entries):
        where = f"extensions[{index}]"
        if not isinstance(entry, dict):
            problems.append(f"{where}: must be an object")
            continue
        if isinstance(entry.get("id"), str):
            ids.append(entry["id"])
            where += f" ({entry['id']})"
        problems.extend(f"{where}: {problem}" for problem in check_entry(entry))
    problems.extend(f"`{id_}` is listed more than once" for id_, count in sorted(Counter(ids).items()) if count > 1)
    if ids != sorted(ids):
        problems.append("entries must be sorted by `id`")
    return problems


def check_files(registry: Path, alias: Path, *, sync: bool = False) -> list[str]:
    try:
        content = registry.read_bytes()
        document = load(content)
    except (OSError, UnicodeError, ValueError) as error:
        return [f"{registry.name}: {error}"]
    problems = check(document)
    if problems:
        return problems
    try:
        if sync:
            alias.write_bytes(content)
        elif alias.read_bytes() != content:
            problems.append(f"{alias.name} differs from {registry.name}; run python scripts/check.py --sync")
    except OSError as error:
        problems.append(f"{alias.name}: {error}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync", action="store_true", help="regenerate the alias from the validated canonical file")
    args = parser.parse_args()
    problems = check_files(REGISTRY, ALIAS, sync=args.sync)
    for problem in problems:
        print(problem)
    if problems:
        return 1
    count = len(load(REGISTRY.read_bytes())["extensions"])
    print(f"extensions.json / registry.json: {count} v2 extensions, valid and identical (offline validation)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
