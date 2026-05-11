import os
import random
import string
import json
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from rich.console import Console

console = Console()

def generate_random_secret_key():
    chars = string.ascii_letters + string.digits + "!@#$%^&*(-_=+)"
    return "".join(random.choice(chars) for _ in range(50))

def generate_project(project_name: str, is_api: bool):
    cwd = Path.cwd() 
    
    # 1. Création des répertoires physiques
    dirs_to_create = [
        cwd / "apps",
        cwd / "templates",  # Création du dossier templates à la racine du projet
        cwd / project_name,
        cwd / project_name / "settings"
    ]
    
    for directory in dirs_to_create:
        directory.mkdir(parents=True, exist_ok=True)
        if directory.name != "apps" and directory.name != "templates":
            (directory / "__init__.py").touch()

    # 2. Configuration de l'environnement Jinja2
    maker_dir = Path(__file__).resolve().parent.parent
    
    # On charge le dossier 'project' en entier pour accéder à tous les sous-dossiers
    template_dir = maker_dir / "templates" / "project"
    env = Environment(loader=FileSystemLoader(str(template_dir)))
    
    context = {
        "project_name": project_name,
        "is_api": is_api,
        "random_string": generate_random_secret_key()
    }
    
    # --- 3. Génération des settings ---
    settings_dir = cwd / project_name / "settings"
    base_tpl = env.get_template("config/settings/base.py.jinja2")
    
    with open(settings_dir / "base.py", "w", encoding="utf-8") as f:
        f.write(base_tpl.render(context))
        
    with open(settings_dir / "dev.py", "w", encoding="utf-8") as f:
        f.write("from .base import *\n\nDEBUG = True\n")
        
    with open(settings_dir / "prod.py", "w", encoding="utf-8") as f:
        f.write("from .base import *\n\nDEBUG = False\nALLOWED_HOSTS = ['*']\n")
    
    wsgi_tpl = env.get_template("config/wsgi.py.jinja2")
    with open(cwd / project_name / "wsgi.py", "w", encoding="utf-8") as f:
        f.write(wsgi_tpl.render(context))
        
    asgi_tpl = env.get_template("config/asgi.py.jinja2")
    with open(cwd / project_name / "asgi.py", "w", encoding="utf-8") as f:
        f.write(asgi_tpl.render(context))

    # --- 4. Génération de urls.py ---
    urls_tpl = env.get_template("config/urls.py.jinja2")
    with open(cwd / project_name / "urls.py", "w", encoding="utf-8") as f:
        f.write(urls_tpl.render(context))
        
    # --- 5. Génération de manage.py ---
    manage_tpl = env.get_template("manage.py.jinja2")
    with open(cwd / "manage.py", "w", encoding="utf-8") as f:
        f.write(manage_tpl.render(context))
        
    # --- 6. Génération des fichiers .env ---
    env_tpl = env.get_template("env.jinja2")
    env_content = env_tpl.render(context)
    with open(cwd / ".env", "w", encoding="utf-8") as f:
        f.write(env_content)
    with open(cwd / ".env.example", "w", encoding="utf-8") as f:
        f.write(env_content)

    # --- 7. Génération de views.py (Page d'accueil) ---
    try:
        views_tpl = env.get_template("config/views.py.jinja2")
        with open(cwd / project_name / "views.py", "w", encoding="utf-8") as f:
            f.write(views_tpl.render(context))
    except Exception as e:
        console.print(f"[yellow]⚠️ Impossible de générer config/views.py: {e}[/yellow]")

    # --- 8. Génération du HTML (base.html et home.html) Si Web App ---
    if not is_api:
        try:
            # On s'assure que le dossier "templates" cible existe bien
            templates_dir = cwd / "templates"
            templates_dir.mkdir(parents=True, exist_ok=True)
            
            # Génération du base.html
            base_html_tpl = env.get_template("base.html.jinja2")
            with open(templates_dir / "base.html", "w", encoding="utf-8") as f:
                f.write(base_html_tpl.render(context))
                
            # Génération du home.html
            home_html_tpl = env.get_template("home.html.jinja2")
            with open(templates_dir / "home.html", "w", encoding="utf-8") as f:
                f.write(home_html_tpl.render(context))
                
            console.print("   [dim]Templates de base (base.html, home.html) générés avec succès.[/dim]")
        except Exception as e:
            console.print(f"[bold red]Erreur critique lors de la génération HTML : {e}[/bold red]")

    # --- 9. Sauvegarde de la configuration du projet ---
    config_data = {
        "is_api": is_api,
        "project_name": project_name
    }
    with open(cwd / ".djmaker.json", "w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=4)
        
    console.print(f"   [dim]Configuration sauvegardée dans .djmaker.json (Mode API: {is_api})[/dim]")