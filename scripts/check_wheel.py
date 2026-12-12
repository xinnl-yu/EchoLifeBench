"""Verify that a built wheel contains the public package and demo resources."""

from __future__ import annotations

import argparse
from email.parser import Parser
import zipfile
from pathlib import Path

REQUIRED_SUFFIXES = {
    "demo/app.py",
    "demo/data/items.jsonl",
    "demo/static/app.js",
    "demo/static/index.html",
    "demo/static/styles.css",
    "echolifebench/analysis.py",
    "echolifebench/api.py",
    "echolifebench/metrics.py",
    "echolifebench/protocol.py",
    "echolifebench/schema.py",
    "echolifebench/scoring.py",
}


def find_wheel(path: Path) -> Path:
    if path.is_file():
        return path
    wheels = sorted(path.glob("echolifebench-*.whl"))
    if len(wheels) != 1:
        raise ValueError(f"expected exactly one EchoLifeBench wheel in {path}, found {len(wheels)}")
    return wheels[0]


def missing_entries(wheel: Path) -> list[str]:
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
    return sorted(
        suffix for suffix in REQUIRED_SUFFIXES if not any(name.endswith(suffix) for name in names)
    )


def missing_requirements(wheel: Path) -> list[str]:
    with zipfile.ZipFile(wheel) as archive:
        metadata_names = [
            name for name in archive.namelist() if name.endswith(".dist-info/METADATA")
        ]
        if len(metadata_names) != 1:
            return ["valid .dist-info/METADATA"]
        metadata = Parser().parsestr(archive.read(metadata_names[0]).decode("utf-8"))
    requirements = metadata.get_all("Requires-Dist", [])
    return [] if any(requirement.lower().startswith("numpy") for requirement in requirements) else ["numpy"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path, help="wheel file or directory containing one wheel")
    args = parser.parse_args(argv)
    wheel = find_wheel(args.wheel)
    missing = missing_entries(wheel)
    missing_dependencies = missing_requirements(wheel)
    if missing or missing_dependencies:
        print(f"Wheel check failed: {wheel}")
        for entry in missing:
            print(f"- missing: {entry}")
        for dependency in missing_dependencies:
            print(f"- missing dependency metadata: {dependency}")
        return 1
    print(f"Wheel check passed: {wheel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
