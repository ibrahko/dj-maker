"""Prompts interactifs pour la commande `dj-maker add-api-view`."""
import questionary
from maker.utils.validators import validate_view_name, validate_app_name


HTTP_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]


def ask_api_view_details(app_name: str = None) -> dict:
    """Collecte les infos pour créer une APIView personnalisée."""
    if not app_name:
        app_name = questionary.text(
            "Dans quelle application ?",
            validate=validate_app_name,
        ).ask()

    if not app_name:
        return {}

    view_name = questionary.text(
        "Nom de la vue (ex: ProductStatsView) :",
        validate=validate_view_name,
    ).ask()

    if not view_name:
        return {}

    http_methods = questionary.checkbox(
        "Méthodes HTTP à implémenter :",
        choices=HTTP_METHODS,
        default=["GET"],
    ).ask()

    if not http_methods:
        http_methods = ["GET"]

    url_path = questionary.text(
        "Chemin URL (ex: stats/) :",
        default=f"{view_name.lower().replace('view', '')}/",
    ).ask() or "endpoint/"

    requires_auth = questionary.confirm(
        "Requiert une authentification JWT ?",
        default=True,
    ).ask()

    return {
        "app_name": app_name,
        "view_name": view_name,
        "http_methods": http_methods,
        "url_path": url_path,
        "requires_auth": requires_auth if requires_auth is not None else True,
    }
