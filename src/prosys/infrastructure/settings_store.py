from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_SETTINGS: dict[str, Any] = {
    "recent_projects": [],
    "last_project_parent": "",
    "main_window_geometry": "",
    "main_window_state": "",
    "main_window_layout_version": 0,
}


class SettingsStore:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return dict(DEFAULT_SETTINGS)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        merged = dict(DEFAULT_SETTINGS)
        merged.update(data)
        return merged

    def save(self, data: dict[str, Any]) -> None:
        merged = dict(DEFAULT_SETTINGS)
        merged.update(data)
        self.path.write_text(json.dumps(merged, indent=2, ensure_ascii=True), encoding="utf-8")

    def get(self, key: str, default: Any = None) -> Any:
        return self.load().get(key, default)

    def set(self, key: str, value: Any) -> None:
        data = self.load()
        data[key] = value
        self.save(data)

    def recent_projects(self) -> list[Path]:
        projects = [Path(item) for item in self.get("recent_projects", [])]
        return [item for item in projects if item.exists()]

    def record_recent_project(self, project_dir: Path) -> None:
        normalized = str(Path(project_dir))
        existing = [str(item) for item in self.recent_projects()]
        updated = [normalized]
        updated.extend(item for item in existing if item != normalized)
        self.set("recent_projects", updated[:10])
