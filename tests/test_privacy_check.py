from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.privacy_check import findings


def test_privacy_check_accepts_text_tree():
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory)
        (root / "README.md").write_text("safe synthetic example", encoding="utf-8")
        assert findings(root) == []


def test_privacy_check_rejects_clinical_extension():
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory)
        (root / "patient.dcm").write_bytes(b"DICM")
        assert findings(root) == ["clinical-data extension: patient.dcm"]
