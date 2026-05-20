from __future__ import annotations

from pathlib import Path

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
