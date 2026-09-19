"""
Validateurs pour les entrées utilisateur des commandes dj-maker.
Compatibles questionary (retournent True ou un message d'erreur string).
"""
import re
from maker.constants import (
    RESERVED_NAMES,
    MAX_PROJECT_NAME_LENGTH,
    MAX_APP_NAME_LENGTH,
    MAX_MODEL_NAME_LENGTH,
    MAX_FIELD_NAME_LENGTH,
)

_IDENTIFIER_RE = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]*$')
_FK_RE = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]*\.[A-Z][a-zA-Z0-9_]*$')


def _base_identifier(value: str, label: str, max_len: int) -> bool | str:
    if not value or not value.strip():
        return f"{label} ne peut pas être vide."
    if not _IDENTIFIER_RE.match(value):
        return f"{label} doit être un identifiant Python valide (lettres, chiffres, _)."
    if len(value) > max_len:
        return f"{label} trop long (max {max_len} caractères)."
    if value.lower() in RESERVED_NAMES:
        return f"'{value}' est un nom réservé, choisis-en un autre."
    return True


def validate_project_name(value: str) -> bool | str:
    """Nom de projet : snake_case, pas réservé."""
    result = _base_identifier(value, "Nom de projet", MAX_PROJECT_NAME_LENGTH)
    if result is not True:
        return result
    if value[0].isupper():
        return "Le nom de projet doit être en minuscules (snake_case)."
    return True


def validate_app_name(value: str) -> bool | str:
    """Nom d'application : snake_case, pas réservé."""
    result = _base_identifier(value, "Nom d'application", MAX_APP_NAME_LENGTH)
    if result is not True:
        return result
    if value[0].isupper():
        return "Le nom d'application doit être en minuscules (snake_case)."
    return True


def validate_model_name(value: str) -> bool | str:
    """Nom de modèle : PascalCase, pas réservé."""
    result = _base_identifier(value, "Nom de modèle", MAX_MODEL_NAME_LENGTH)
    if result is not True:
        return result
    if not value[0].isupper():
        return "Le nom de modèle doit être en PascalCase (ex: UserProfile)."
    return True


def validate_field_name(value: str) -> bool | str:
    """Nom de champ : snake_case, pas réservé, pas 'id'."""
    result = _base_identifier(value, "Nom de champ", MAX_FIELD_NAME_LENGTH)
    if result is not True:
        return result
    if value.lower() in {"id", "pk", "created_at", "updated_at"}:
        return f"'{value}' est généré automatiquement par Django."
    if value[0].isupper():
        return "Le nom de champ doit être en snake_case."
    return True


def validate_fk_target(value: str) -> bool | str:
    """Cible FK : format 'app.Model' (ex: products.Product)."""
    if not value or not value.strip():
        return "La cible de la ForeignKey ne peut pas être vide."
    if not _FK_RE.match(value):
        return "Format attendu : app.Model (ex: products.Product)."
    return True


def validate_view_name(value: str) -> bool | str:
    """Nom de vue : PascalCase se terminant par View."""
    result = _base_identifier(value, "Nom de vue", 80)
    if result is not True:
        return result
    if not value[0].isupper():
        return "Le nom de vue doit être en PascalCase (ex: ProductListView)."
    if not value.endswith("View"):
        return "Le nom de vue doit se terminer par 'View' (ex: ProductListView)."
    return True
