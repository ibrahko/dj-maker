"""Prompts interactifs pour la commande `dj-maker add-app`."""
import questionary
from maker.utils.validators import validate_app_name


def ask_app_details(app_name: str = None) -> dict:
    """Retourne {'app_name': str}."""
    if not app_name:
        app_name = questionary.text(
            "Nom de la nouvelle application :",
            validate=validate_app_name,
        ).ask()

    if not app_name:
        return {}

    return {"app_name": app_name}
