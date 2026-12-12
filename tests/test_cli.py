"""Command-line behavior tests."""

from pathlib import Path
from tempfile import TemporaryDirectory

from echolifebench.score import main

ROOT = Path(__file__).resolve().parents[1]


def test_score_cli_creates_output_directory():
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        output = Path(directory) / "nested" / "report.json"
        exit_code = main(
            [
                str(ROOT / "examples" / "items.jsonl"),
                str(ROOT / "examples" / "predictions.jsonl"),
                "--out",
                str(output),
            ]
        )
        assert exit_code == 0
        assert output.is_file()
