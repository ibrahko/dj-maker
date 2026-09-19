"""
Générateur pour la commande `dj-maker add-api-view`.
Crée une APIView simple (non-CRUD) dans une application existante.
"""

from pathlib import Path
from rich.console import Console

from maker.generators.file_writer import read_file, write_file, file_is_empty

console = Console()


def _build_view_code(view_data: dict) -> str:
    """Génère le code Python de l'APIView."""
    view_name   = view_data["view_name"]
    methods     = view_data["http_methods"]
    requires_auth = view_data["requires_auth"]

    permission = (
        "IsAuthenticated" if requires_auth else "AllowAny"
    )
    perm_import = (
        "IsAuthenticated" if requires_auth else "AllowAny"
    )

    method_blocks = []
    for method in methods:
        m = method.lower()
        method_blocks.append(
            f"    def {m}(self, request, *args, **kwargs):\n"
            f"        \"\"\"\n"
            f"        Gestion de la méthode {method.upper()}.\n"
            f"        \"\"\"\n"
            f"        return Response({{\"message\": \"TODO: implement {m}\"}})\n"
        )

    return (
        f"from rest_framework.views import APIView\n"
        f"from rest_framework.response import Response\n"
        f"from rest_framework.permissions import {perm_import}\n"
        f"from drf_spectacular.utils import extend_schema\n\n\n"
        f"class {view_name}(APIView):\n"
        f"    \"\"\"\n"
        f"    Vue {view_name} — générée par dj-maker.\n"
        f"    Méthodes : {', '.join(methods)}\n"
        f"    \"\"\"\n"
        f"    permission_classes = [{permission}]\n\n"
        + "\n".join(method_blocks)
    )


def _register_view_url(urls_path: Path, view_data: dict) -> bool:
    """Ajoute la route de la vue dans urls.py de l'application."""
    view_name = view_data["view_name"]
    url_path  = view_data["url_path"]
    url_name  = view_name.replace("View", "").lower()

    content = read_file(urls_path)
    if content is None:
        content = (
            "from django.urls import path\n"
            "from . import views\n\n"
            f"app_name = '{view_data['app_name']}'\n"
            "urlpatterns = [\n"
            "]\n"
        )

    # Éviter les doublons
    if view_name in content:
        console.print(f"[yellow]⚠️  La vue '{view_name}' est déjà enregistrée dans urls.py.[/yellow]")
        return False

    # Import de la vue
    if "from . import views" in content:
        pass  # On utilisera views.ViewName
    elif f"from .views import" in content:
        content = content.replace(
            "from .views import",
            f"from .views import {view_name},"
        )

    # Ajout de la route
    route = f"    path('{url_path}', views.{view_name}.as_view(), name='{url_name}'),\n"
    content = content.replace("urlpatterns = [", f"urlpatterns = [\n{route}")

    write_file(urls_path, content)
    return True


def generate_api_view(view_data: dict) -> bool:
    """
    Point d'entrée principal.
    Ajoute une APIView dans l'app cible et enregistre son URL.

    Args:
        view_data: dict avec les clés app_name, view_name, http_methods, url_path, requires_auth

    Returns:
        True si succès, False sinon.
    """
    cwd      = Path.cwd()
    app_name = view_data["app_name"]
    app_dir  = cwd / "apps" / app_name

    if not app_dir.exists():
        console.print(f"[bold red]❌ L'application '{app_name}' n'existe pas dans apps/.[/bold red]")
        return False

    # 1. Ajouter la vue dans views.py
    views_path  = app_dir / "views.py"
    view_code   = _build_view_code(view_data)

    if file_is_empty(views_path):
        write_file(views_path, view_code)
    else:
        current = read_file(views_path) or ""
        if view_data["view_name"] in current:
            console.print(
                f"[yellow]⚠️  '{view_data['view_name']}' existe déjà dans views.py.[/yellow]"
            )
            return False
        # Ajouter un import APIView/Response en tête si pas déjà présent
        if "from rest_framework.views import APIView" not in current:
            write_file(views_path, view_code + "\n\n" + current)
        else:
            write_file(views_path, current + "\n\n" + view_code)

    # 2. Enregistrer l'URL
    _register_view_url(app_dir / "urls.py", view_data)

    console.print(
        f"[bold green]✅ Vue '{view_data['view_name']}' créée dans 'apps/{app_name}/views.py'.[/bold green]"
    )
    console.print(
        f"   [dim]Route : api/{app_name}/{view_data['url_path']}[/dim]"
    )
    return True
