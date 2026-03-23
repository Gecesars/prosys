from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

try:
    from platformdirs import user_config_dir, user_data_dir, user_log_dir
except ImportError:  # pragma: no cover - fallback only matters without dependency installed.
    def user_config_dir(appname: str, appauthor: str) -> str:
        return str(Path.home() / ".config" / appauthor / appname)

    def user_data_dir(appname: str, appauthor: str) -> str:
        return str(Path.home() / ".local" / "share" / appauthor / appname)

    def user_log_dir(appname: str, appauthor: str) -> str:
        return str(Path.home() / ".local" / "state" / appauthor / appname / "logs")


APP_NAME = "Prosys"
APP_AUTHOR = "Gecesars"


@dataclass(frozen=True, slots=True)
class AppPaths:
    project_root: Path
    workspace_root: Path
    user_config_dir: Path
    user_data_dir: Path
    user_log_dir: Path
    settings_file: Path


def resolve_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def resolve_workspace_root() -> Path:
    return resolve_project_root().parent


def build_app_paths() -> AppPaths:
    project_root = resolve_project_root()
    workspace_root = resolve_workspace_root()
    config_dir = Path(user_config_dir(APP_NAME, APP_AUTHOR))
    data_dir = Path(user_data_dir(APP_NAME, APP_AUTHOR))
    log_dir = Path(user_log_dir(APP_NAME, APP_AUTHOR))

    config_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    return AppPaths(
        project_root=project_root,
        workspace_root=workspace_root,
        user_config_dir=config_dir,
        user_data_dir=data_dir,
        user_log_dir=log_dir,
        settings_file=config_dir / "settings.json",
    )


