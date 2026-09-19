"""
Centralise toutes les opérations I/O sur le système de fichiers.
"""
from pathlib import Path
from typing import Optional


def ensure_dir(path: Path) -> Path:
    """Crée le dossier et tous ses parents si nécessaire."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def touch_file(path: Path) -> Path:
    """Crée un fichier vide s'il n'existe pas."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=True)
    return path


def write_file(path: Path, content: str, encoding: str = "utf-8") -> Path:
    """Écrit (écrase) le contenu dans un fichier."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding=encoding)
    return path


def append_file(path: Path, content: str, encoding: str = "utf-8") -> Path:
    """Ajoute du contenu à la fin d'un fichier."""
    with open(path, "a", encoding=encoding) as f:
        f.write(content)
    return path


def read_file(path: Path, encoding: str = "utf-8") -> Optional[str]:
    """Lit le contenu d'un fichier. Retourne None si inexistant."""
    try:
        return path.read_text(encoding=encoding)
    except (FileNotFoundError, OSError):
        return None


def file_is_empty(path: Path) -> bool:
    """Retourne True si le fichier n'existe pas ou est vide."""
    if not path.exists():
        return True
    return path.stat().st_size == 0


def safe_insert_after(path: Path, anchor: str, new_content: str) -> bool:
    """
    Insère new_content juste après la première occurrence de anchor dans path.
    Idempotent : ne ré-insère pas si new_content est déjà présent.
    Retourne True si insertion effectuée, False si déjà présent ou anchor absent.
    """
    content = read_file(path)
    if content is None:
        return False
    if new_content.strip() in content:
        return False
    idx = content.find(anchor)
    if idx == -1:
        return False
    insert_pos = idx + len(anchor)
    # Sauter jusqu'à la fin de la ligne anchor
    end_of_line = content.find('\n', insert_pos)
    if end_of_line == -1:
        end_of_line = insert_pos
    new_text = content[: end_of_line + 1] + new_content + content[end_of_line + 1 :]
    write_file(path, new_text)
    return True


def create_init_files(*dirs: Path) -> None:
    """Crée des fichiers __init__.py vides dans chaque dossier."""
    for d in dirs:
        ensure_dir(d)
        init = d / "__init__.py"
        if not init.exists():
            touch_file(init)
