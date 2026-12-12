from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.privacy_check import MAX_PUBLIC_FILE_BYTES, findings


def test_privacy_check_accepts_text_tree():
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory)
        (root / "README.md").write_text("safe synthetic example", encoding="utf-8")
        assert findings(root) == []


def test_privacy_check_rejects_clinical_extension():
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory)
        (root / "patient.dcm").write_bytes(b"DICM")
        assert findings(root, all_files=True) == ["clinical-data extension: patient.dcm"]


def test_privacy_check_rejects_token_and_large_file():
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory)
        (root / "notes.txt").write_text("sk-" + "a" * 24, encoding="utf-8")
        large_file = root / "large.bin"
        large_file.write_bytes(b"")
        with large_file.open("r+b") as handle:
            handle.truncate(MAX_PUBLIC_FILE_BYTES + 1)
        assert findings(root, all_files=True) == [
            "file exceeds 20 MiB: large.bin",
            "OpenAI-style token: notes.txt",
        ]


def test_privacy_check_rejects_unlisted_media():
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory)
        (root / "patient.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        (root / "clip.mp4").write_bytes(b"\x00\x00\x00\x18ftypmp42")
        assert findings(root, all_files=True) == [
            "unapproved media file: clip.mp4",
            "unapproved media file: patient.png",
        ]


def test_privacy_check_accepts_only_allowlisted_media():
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory)
        figures = root / "figures"
        figures.mkdir()
        (figures / "fig1.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        (root / "docs").mkdir()
        (root / "docs" / "media_allowlist.txt").write_text(
            "# approved paper figures\n\nfigures/fig1.png\n",
            encoding="utf-8",
        )
        assert findings(root, all_files=True) == []
        (figures / "fig2.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        assert findings(root, all_files=True) == ["unapproved media file: figures/fig2.png"]
