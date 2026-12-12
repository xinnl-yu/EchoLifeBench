"""Fail when a public checkout contains likely clinical data or credentials."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
from pathlib import Path

FORBIDDEN_SUFFIXES = {
    ".dcm",
    ".dicom",
    ".nii",
    ".mha",
    ".mhd",
    ".nrrd",
}
# Raster images and videos are rejected by default because clinical frames are
# routinely exported to these formats. Only files listed in the per-tree
# allowlist (``docs/media_allowlist.txt``) may be committed without an explicit
# human review.
MEDIA_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".bmp",
    ".gif",
    ".tif",
    ".tiff",
    ".webp",
    ".heic",
    ".mp4",
    ".avi",
    ".mov",
    ".mkv",
    ".wmv",
    ".webm",
}
MEDIA_ALLOWLIST = Path("docs") / "media_allowlist.txt"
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
SKIPPED_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", "build", "dist"}


def _candidate_files(root: Path, all_files: bool) -> list[Path]:
    if not all_files:
        result = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "ls-files",
                "-z",
                "--cached",
                "--others",
                "--exclude-standard",
            ],
            capture_output=True,
            check=False,
        )
        if result.returncode == 0:
            return [
                root / os.fsdecode(name)
                for name in result.stdout.split(b"\0")
                if name
            ]
    return [
        path
        for path in root.rglob("*")
        if not any(part.lower() in SKIPPED_DIRS for part in path.relative_to(root).parts)
    ]


def _allowed_media(root: Path) -> set[str]:
    """Read the explicit media allowlist for one checkout.

    The file holds one repository-relative POSIX path per line; blank lines and
    ``#`` comments are ignored. A missing file means no media is approved.
    """
    path = root / MEDIA_ALLOWLIST
    if not path.is_file():
        return set()
    allowed: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        entry = line.strip()
        if not entry or entry.startswith("#"):
            continue
        allowed.add(entry.casefold())
    return allowed


def findings(root: Path, all_files: bool = False) -> list[str]:
    issues: list[str] = []
    allowed_media = _allowed_media(root)
    for path in sorted(_candidate_files(root, all_files)):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        lower_name = path.name.lower()
        suffixes = "".join(path.suffixes).lower()
        if path.suffix.lower() in FORBIDDEN_SUFFIXES or suffixes.endswith(".nii.gz"):
            issues.append(f"clinical-data extension: {relative}")
            continue
        if path.suffix.lower() in MEDIA_SUFFIXES:
            if relative.casefold() not in allowed_media:
                issues.append(f"unapproved media file: {relative}")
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
    parser.add_argument(
        "--all-files",
        action="store_true",
        help="scan ignored files too; the default scans tracked and unignored files",
    )
    args = parser.parse_args(argv)
    issues = findings(args.root.resolve(), all_files=args.all_files)
    if issues:
        print("Public-release privacy check failed:")
        for issue in issues:
            print(f"- {issue}")
        return 1
    print("Public-release privacy check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
