from __future__ import annotations

import json
from pathlib import Path

import pytest

from satchel.cli import main


def test_init_generate_check_roundtrip(tmp_path: Path) -> None:
    package = tmp_path / "my-plugin"

    assert main(["init", str(package)]) == 0
    assert (package / "satchel.yaml").exists()
    assert (package / "skills/example/SKILL.md").exists()

    assert main(["generate", str(package)]) == 0
    assert main(["check", str(package)]) == 0

    (package / ".claude-plugin/plugin.json").write_text("{}\n", encoding="utf-8")
    assert main(["check", str(package)]) == 1


def test_check_json_reports_stale_outputs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    package = tmp_path / "my-plugin"

    assert main(["init", str(package)]) == 0
    assert main(["generate", str(package)]) == 0
    (package / ".claude-plugin/plugin.json").write_text("{}\n", encoding="utf-8")
    capsys.readouterr()

    assert main(["check", str(package), "--json"]) == 1
    captured = capsys.readouterr()
    result = json.loads(captured.out)

    assert captured.err == ""
    assert result["ok"] is False
    assert result["summary"]["errors"] == 1
    assert result["diagnostics"][0]["code"] == "SATCHEL_GENERATED_STALE"
    assert result["diagnostics"][0]["target"] == "claude"


def test_version_flag(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])

    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == "satchel 0.1.0"


def test_smoke_regenerates_and_validates_clean_copy(tmp_path: Path) -> None:
    package = tmp_path / "my-plugin"

    assert main(["init", str(package)]) == 0
    assert main(["smoke", str(package)]) == 0

    assert not (package / ".codex-plugin/plugin.json").exists()
    assert not (package / ".claude-plugin/plugin.json").exists()


def test_fixtures_smoke() -> None:
    fixtures_root = Path(__file__).resolve().parents[1] / "fixtures"

    for fixture in sorted(path for path in fixtures_root.iterdir() if path.is_dir()):
        assert main(["smoke", str(fixture)]) == 0, fixture.name
