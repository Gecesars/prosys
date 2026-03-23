from pathlib import Path

from prosys.infrastructure.settings_store import SettingsStore


def test_settings_store_persists_recent_projects(tmp_path: Path) -> None:
    settings = SettingsStore(tmp_path / "settings.json")
    project_dir = tmp_path / "alpha"
    project_dir.mkdir()

    settings.record_recent_project(project_dir)

    assert settings.recent_projects() == [project_dir]
    assert settings.get("recent_projects") == [str(project_dir)]

