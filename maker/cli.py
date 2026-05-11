import typer
from rich.console import Console
from rich.panel import Panel
import questionary
from generators.project_generator import generate_project
from generators.app_generator import generate_app
from prompts.model import ask_model_details
from generators.model_generator import generate_crud
from generators.auth_generator import setup_auth
import json
from pathlib import Path

# Configuration de l'application Typer
app = typer.Typer(
    name="dj-maker",
    help="Générateur CLI pour architectures Django modulaires.",
    add_completion=False,
)
console = Console()

def get_project_config():
    """Lit le fichier de configuration caché pour connaître le type de projet."""
    config_path = Path.cwd() / ".djmaker.json"
    if config_path.exists():
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data
        except json.JSONDecodeError:
            console.print("[yellow]⚠️ Le fichier .djmaker.json est corrompu. Mode API par défaut.[/yellow]")
            return {"is_api": True}
    
    console.print("[yellow]⚠️ Fichier .djmaker.json introuvable. Mode API par défaut.[/yellow]")
    return {"is_api": True} # Par défaut, on suppose que c'est une API

@app.command(name="init-project")
def init_project():
    """
    Initialise un nouveau projet Django modulaire (settings dev/prod, dossier apps).
    """
    console.print(Panel.fit("[bold blue]🚀 Initialisation d'un nouveau projet Django[/bold blue]"))
    
    project_name = questionary.text(
        "Nom du projet (dossier de configuration) :", default="config",
        validate=lambda text: True if len(text) > 0 and text.isidentifier() else "Le nom du projet doit être un identifiant valide."
    ).ask()
    
    if not project_name:
        console.print("[red]❌ Action annulée.[/red]")
        raise typer.Exit(1)
        
    project_type = questionary.select(
        "Type de projet :",
        choices=["API (Django REST Framework)", "Web App (Templates HTML)"]
    ).ask()
    
    if not project_type:
        console.print("[red]❌ Action annulée.[/red]")
        raise typer.Exit(1)
        
    is_api = "API" in project_type

    console.print(f"\n[yellow]⏳ Génération de l'architecture pour le projet '{project_name}'...[/yellow]")
    
    # Appel du générateur !
    generate_project(project_name=project_name, is_api=is_api)
    
    console.print(f"[bold green]✅ Projet '{project_name}' initialisé avec succès ![/bold green]")
    console.print("   [dim]Dossiers créés : apps/, config/settings/ (base.py, dev.py, prod.py)[/dim]")


@app.command(name="add-app")
def add_app(app_name: str = typer.Argument(None, help="Nom de l'application à créer")):
    """
    Génère une nouvelle application dans le dossier apps/.
    """
    console.print(Panel.fit("[bold cyan]📦 Ajout d'une nouvelle application modulaire[/bold cyan]"))
    
    if not app_name:
        app_name = questionary.text(
            "Nom de la nouvelle application :",
            validate=lambda text: True if len(text) > 0 and text.isidentifier() else "Le nom de l'application doit être un identifiant valide."
        ).ask()
        
        if not app_name:
            console.print("[red]❌ Action annulée.[/red]")
            raise typer.Exit(1)
            
    console.print(f"[yellow]⏳ Création de l'application 'apps/{app_name}'...[/yellow]")
    
    config = get_project_config()
    is_api = config.get("is_api", True)
    
    success = generate_app(app_name=app_name, is_api=is_api)
    
    if success:
        console.print(f"[bold green]✅ Application '{app_name}' créée avec succès ![/bold green]")
        if is_api:
            console.print("   [dim]Fichiers générés : models.py, views.py, services.py, serializers.py...[/dim]")
        else:
            console.print("   [dim]Fichiers générés : models.py, views.py, forms.py, urls.py...[/dim]")
        console.print("   [dim]L'application a été automatiquement ajoutée à LOCAL_APPS et aux routes principales.[/dim]")


@app.command(name="add-model")
def add_model(app_name: str = typer.Argument(None, help="Nom de l'app où ajouter le modèle")):
    """
    Crée un modèle interactif et l'ajoute à une application existante.
    """
    if not app_name:
        app_name = questionary.text(
            "Dans quelle application veux-tu ajouter ce modèle ?",
            validate=lambda text: True if len(text) > 0 else "Le nom de l'application est requis."
        ).ask()
        
        if not app_name:
            console.print("[red]❌ Action annulée.[/red]")
            raise typer.Exit(1)

    console.print(Panel.fit(f"[bold magenta]📝 Création d'un Modèle dans '{app_name}'[/bold magenta]"))
    
    # Appel de l'interface avec validation stricte intégrée
    model_data = ask_model_details()
    
    config = get_project_config()
    is_api = config.get("is_api", True)
    
    # Appel du générateur
    success = generate_crud(app_name=app_name, model_data=model_data, is_api=is_api)
    
    if success:
        console.print("[dim]Tu peux maintenant lancer: python manage.py makemigrations[/dim]")


@app.command(name="add-auth")
def add_auth():
    """
    Génère l'application 'accounts' avec un modèle CustomUser et l'authentification (JWT ou Web).
    """
    console.print(Panel.fit("[bold blue]🔐 Configuration de l'Authentification[/bold blue]"))
    
    config = get_project_config()
    is_api = config.get("is_api", True)
    
    success = setup_auth(is_api=is_api)
    
    if success:
        console.print("[dim]Tu peux maintenant lancer: python manage.py makemigrations accounts[/dim]")


if __name__ == "__main__":
    app()