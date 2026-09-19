"""Prompts interactifs pour la commande `dj-maker new`."""
import questionary
from maker.utils.validators import validate_project_name


def ask_project_details() -> dict:
    """Pose les questions pour initialiser un projet et retourne un dict."""
    project_name = questionary.text(
        "Nom du projet :",
        default="config",
        validate=validate_project_name,
    ).ask()

    if not project_name:
        return {}

    project_type = questionary.select(
        "Type de projet :",
        choices=["API (Django REST Framework)", "Web App (Templates HTML)"],
    ).ask()

    if not project_type:
        return {}

    is_api = "API" in project_type

    return {
        "project_name": project_name,
        "project_type": "api" if is_api else "web",
        "is_api": is_api,
    }
