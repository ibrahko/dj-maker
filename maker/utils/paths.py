"""
Résolution de chemins pour un projet dj-maker.
"""
from pathlib import Path
from typing import Optional

from maker.constants import DJMAKER_CONFIG_FILE


def get_apps_dir(project_root: Optional[Path] = None) -> Path:
    root = project_root or Path.cwd()
    return root / "apps"


def get_app_dir(app_name: str, project_root: Optional[Path] = None) -> Path:
    from maker.utils.naming import to_snake_case
    return get_apps_dir(project_root) / to_snake_case(app_name).lower()


def get_settings_base(project_root: Optional[Path] = None) -> Optional[Path]:
    """Trouve config/settings/base.py en ignorant venv."""
    root = project_root or Path.cwd()
    for candidate in root.rglob("settings/base.py"):
        parts = candidate.parts
        skip = False
        for bad in ("venv", ".venv", "env", "__pycache__", ".git"):
            if bad in parts:
                skip = True
                break
        if not skip:
            return candidate
    return None


def get_project_urls(project_root: Optional[Path] = None) -> Optional[Path]:
    """Trouve config/urls.py."""
    root = project_root or Path.cwd()
    for candidate in root.rglob("config/urls.py"):
        parts = candidate.parts
        skip = any(bad in parts for bad in ("venv", ".venv", "env", "__pycache__"))
        if not skip:
            return candidate
    return None


def get_djmaker_config(project_root: Optional[Path] = None) -> Path:
    root = project_root or Path.cwd()
    return root / DJMAKER_CONFIG_FILE


def get_manage_py(project_root: Optional[Path] = None) -> Optional[Path]:
    root = project_root or Path.cwd()
    p = root / "manage.py"
    return p if p.exists() else None


def get_requirements_dir(project_root: Optional[Path] = None) -> Path:
    root = project_root or Path.cwd()
    return root / "requirements"


def get_backups_dir(project_root: Optional[Path] = None) -> Path:
    root = project_root or Path.cwd()
    return root / ".djmaker_backups"


def get_venv_python(project_root: Optional[Path] = None) -> Optional[Path]:
    root = project_root or Path.cwd()
    for candidate in [
        root / "venv" / "bin" / "python",
        root / "venv" / "Scripts" / "python.exe",
        root / ".venv" / "bin" / "python",
    ]:
        if candidate.exists():
            return candidate
    return None


def get_venv_pip(project_root: Optional[Path] = None) -> Optional[Path]:
    root = project_root or Path.cwd()
    for candidate in [
        root / "venv" / "bin" / "pip",
        root / "venv" / "Scripts" / "pip.exe",
        root / ".venv" / "bin" / "pip",
    ]:
        if candidate.exists():
            return candidate
    return None


def is_djmaker_project(project_root: Optional[Path] = None) -> bool:
    """Vérifie qu'on est bien à la racine d'un projet dj-maker."""
    root = project_root or Path.cwd()
    return (
        (root / DJMAKER_CONFIG_FILE).exists()
        and (root / "apps").exists()
        and (root / "manage.py").exists()
    )
