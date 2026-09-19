import json
from pathlib import Path

import typer
import questionary
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from maker.core.project_generator import generate_project
from maker.generators.app_generator import generate_app
from maker.generators.model_generator import generate_crud
from maker.generators.auth_generator import setup_auth
from maker.generators.view_generator import generate_api_view
from maker.prompts.model import ask_model_details
from maker.prompts.api import ask_api_view_details
from maker.constants import VERSION

app = typer.Typer(
    name="dj-maker",
    help="Generateur CLI pour architectures Django modulaires.",
    add_completion=False,
)
console = Console()


def get_project_config():
    config_path = Path.cwd() / ".djmaker.json"
    if config_path.exists():
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            console.print("[yellow]Fichier .djmaker.json corrompu. Mode API par defaut.[/yellow]")
            return {"is_api": True}
    return {"is_api": True}


def save_project_config(config_data, target_dir="."):
    config_path = Path(target_dir) / ".djmaker.json"
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=4)


@app.command(name="new")
def init_project():
    """Initialise un nouveau projet Django modulaire."""
    console.print(Panel.fit("[bold blue]Initialisation d un nouveau projet Django[/bold blue]"))

    project_name = questionary.text(
        "Nom du projet :", default="config",
        validate=lambda t: True if len(t) > 0 and t.isidentifier() else "Nom invalide."
    ).ask()
    if not project_name:
        console.print("[red]Action annulee.[/red]")
        raise typer.Exit(1)

    project_type = questionary.select(
        "Type de projet :",
        choices=["API (Django REST Framework)", "Web App (Templates HTML)"]
    ).ask()
    if not project_type:
        console.print("[red]Action annulee.[/red]")
        raise typer.Exit(1)

    db_choice = questionary.select(
        "Base de donnees :",
        choices=[
            "SQLite  (dev local, aucune config requise)",
            "PostgreSQL  (recommande en production)",
            "MySQL  (production)",
        ]
    ).ask()
    if not db_choice:
        console.print("[red]Action annulee.[/red]")
        raise typer.Exit(1)

    db_type = "sqlite"
    if "PostgreSQL" in db_choice:
        db_type = "postgresql"
    elif "MySQL" in db_choice:
        db_type = "mysql"

    db_config = {
        "db_type": db_type,
        "db_name": project_name,
        "db_user": "",
        "db_password": "",
        "db_host": "localhost",
        "db_port": "",
    }

    if db_type in ("postgresql", "mysql"):
        default_port = "5432" if db_type == "postgresql" else "3306"
        db_config["db_name"]     = questionary.text("Nom de la base :", default=project_name).ask() or project_name
        db_config["db_user"]     = questionary.text("Utilisateur :", default="postgres" if db_type == "postgresql" else "root").ask() or ""
        db_config["db_password"] = questionary.password("Mot de passe :").ask() or ""
        db_config["db_host"]     = questionary.text("Hote :", default="localhost").ask() or "localhost"
        db_config["db_port"]     = questionary.text("Port :", default=default_port).ask() or default_port

    is_api = "API" in project_type
    console.print(f"\n[yellow]Generation de l architecture pour '{project_name}'...[/yellow]")

    success = generate_project(
        project_name=project_name,
        project_type="api" if is_api else "web",
        db_config=db_config,
    )

    if success:
        save_project_config({"is_api": is_api, "db_type": db_type}, target_dir=project_name)
        console.print(f"[bold green]Projet '{project_name}' initialise avec succes ![/bold green]")
        console.print("   [dim]Dossiers crees : apps/, config/settings/, requirements/[/dim]")
        console.print("   [dim]Environnement virtuel (venv) cree et dependances installees.[/dim]")
    else:
        raise typer.Exit(1)


@app.command(name="add-app")
def add_app(app_name: str = typer.Argument(None, help="Nom de l application a creer")):
    """Genere une nouvelle application dans le dossier apps/."""
    console.print(Panel.fit("[bold cyan]Ajout d une nouvelle application modulaire[/bold cyan]"))

    if not app_name:
        app_name = questionary.text(
            "Nom de la nouvelle application :",
            validate=lambda t: True if len(t) > 0 and t.isidentifier() else "Nom invalide."
        ).ask()
        if not app_name:
            console.print("[red]Action annulee.[/red]")
            raise typer.Exit(1)

    console.print(f"[yellow]Creation de l application 'apps/{app_name}'...[/yellow]")

    config = get_project_config()
    is_api = config.get("is_api", True)
    success = generate_app(app_name=app_name, is_api=is_api)

    if success:
        console.print(f"[bold green]Application '{app_name}' creee avec succes ![/bold green]")
        if is_api:
            console.print("   [dim]Fichiers : models.py, views.py, services.py, serializers.py...[/dim]")
        else:
            console.print("   [dim]Fichiers : models.py, views.py, forms.py, urls.py...[/dim]")
        console.print("   [dim]App enregistree dans LOCAL_APPS et les routes principales.[/dim]")


@app.command(name="add-model")
def add_model(app_name: str = typer.Argument(None, help="Nom de l app ou ajouter le modele")):
    """Cree un modele interactif et l ajoute a une application existante."""
    if not app_name:
        app_name = questionary.text(
            "Dans quelle application veux-tu ajouter ce modele ?",
            validate=lambda t: True if len(t) > 0 else "Requis."
        ).ask()
        if not app_name:
            console.print("[red]Action annulee.[/red]")
            raise typer.Exit(1)

    console.print(Panel.fit(f"[bold magenta]Creation d un Modele dans '{app_name}'[/bold magenta]"))
    model_data = ask_model_details()

    config = get_project_config()
    is_api = config.get("is_api", True)
    success = generate_crud(app_name=app_name, model_data=model_data, is_api=is_api)

    if success:
        console.print("[dim]Lance maintenant: python manage.py makemigrations[/dim]")


@app.command(name="add-auth")
def add_auth():
    """Genere l application accounts avec CustomUser et authentification."""
    console.print(Panel.fit("[bold blue]Configuration de l Authentification[/bold blue]"))

    config = get_project_config()
    is_api = config.get("is_api", True)
    success = setup_auth(is_api=is_api)

    if success:
        console.print("[dim]Lance maintenant: python manage.py makemigrations accounts[/dim]")


@app.command(name="add-api-view")
def add_api_view(app_name: str = typer.Argument(None, help="Application cible")):
    """Genere une APIView simple (non-CRUD) dans une application existante."""
    config = get_project_config()
    if not config.get("is_api", True):
        console.print("[bold red]Cette commande est reservee aux projets API.[/bold red]")
        raise typer.Exit(1)

    console.print(Panel.fit("[bold cyan]Ajout d une APIView personnalisee[/bold cyan]"))
    view_data = ask_api_view_details(app_name=app_name)
    success = generate_api_view(view_data)

    if not success:
        raise typer.Exit(1)


@app.command(name="list")
def list_apps():
    """Liste toutes les applications du projet."""
    cwd = Path.cwd()
    apps_dir = cwd / "apps"

    if not apps_dir.exists():
        console.print("[bold red]Dossier apps/ introuvable. Es-tu a la racine du projet ?[/bold red]")
        raise typer.Exit(1)

    config = get_project_config()
    is_api = config.get("is_api", True)
    mode_label = "[blue]API[/blue]" if is_api else "[green]Web[/green]"

    apps = [
        d for d in sorted(apps_dir.iterdir())
        if d.is_dir() and not d.name.startswith("_") and (d / "__init__.py").exists()
    ]

    if not apps:
        console.print("[yellow]Aucune application trouvee dans apps/.[/yellow]")
        return

    table = Table(title=f"Applications du projet  (mode : {mode_label})", show_lines=True)
    table.add_column("Application", style="bold cyan")
    table.add_column("Fichiers cles", style="dim")
    table.add_column("Modeles", style="magenta")

    for app_path in apps:
        files = [f.name for f in app_path.iterdir() if f.is_file() and f.suffix == ".py"]
        key_files = ", ".join(f for f in ["models.py", "views.py", "serializers.py", "forms.py"] if f in files)
        models_py = app_path / "models.py"
        model_count = 0
        if models_py.exists():
            content = models_py.read_text(encoding="utf-8", errors="ignore")
            model_count = content.count("class ") - content.count("class Meta")
        table.add_row(app_path.name, key_files or "-", str(model_count) if model_count > 0 else "-")

    console.print(table)
    console.print(f"\n[dim]{len(apps)} application(s) trouvee(s)[/dim]")


@app.command(name="version")
def show_version():
    """Affiche la version de dj-maker."""
    console.print(f"[bold]dj-maker[/bold] v{VERSION}")


if __name__ == "__main__":
    app()
