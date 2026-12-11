"""Fail when a public checkout contains likely clinical data or credentials."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

FORBIDDEN_SUFFIXES = {
    ".dcm",
    ".dicom",
    ".nii",
    ".mha",
    ".mhd",
    ".nrrd",
}
FORBIDDEN_NAMES = {
    ".env",
    "id_rsa",
    "id_ed25519",
    "credentials.json",
    "service-account.json",
}
SECRET_PATTERNS = {
    "OpenAI-style token": re.compile(rb"\bsk-[A-Za-z0-9_-]{20,}\b"),
    "GitHub token": re.compile(rb"\b(?:ghp|github_pat)_[A-Za-z0-9_]{20,}\b"),
    "Hugging Face token": re.compile(rb"\bhf_[A-Za-z0-9]{20,}\b"),
    "Google API key": re.compile(rb"\bAIza[A-Za-z0-9_-]{30,}\b"),
    "private key": re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}
MAX_PUBLIC_FILE_BYTES = 20 * 1024 * 1024


def findings(root: Path) -> list[str]:
    issues: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or ".git" in path.parts:
            continue
        relative = path.relative_to(root).as_posix()
        lower_name = path.name.lower()
        suffixes = "".join(path.suffixes).lower()
        if path.suffix.lower() in FORBIDDEN_SUFFIXES or suffixes.endswith(".nii.gz"):
            issues.append(f"clinical-data extension: {relative}")
            continue
        if lower_name in FORBIDDEN_NAMES or lower_name.endswith((".pem", ".p12", ".pfx")):
            issues.append(f"credential-like file: {relative}")
            continue
        if path.stat().st_size > MAX_PUBLIC_FILE_BYTES:
            issues.append(f"file exceeds 20 MiB: {relative}")
            continue
        try:
            payload = path.read_bytes()
        except OSError as error:
            issues.append(f"unreadable file: {relative}: {error}")
            continue
        if b"\x00" in payload[:8192]:
            continue
        for label, pattern in SECRET_PATTERNS.items():
            if pattern.search(payload):
                issues.append(f"{label}: {relative}")
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    issues = findings(args.root.resolve())
    if issues:
        print("Public-release privacy check failed:")
        for issue in issues:
            print(f"- {issue}")
        return 1
    print("Public-release privacy check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
