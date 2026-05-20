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
