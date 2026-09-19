import os
import random
import string
import json
import subprocess
import venv
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from rich.console import Console

console = Console()

def generate_random_secret_key():
    chars = string.ascii_letters + string.digits + "!@#$%^&*(-_=+)"
    return "".join(random.choice(chars) for _ in range(50))

def generate_project(project_name: str, project_type: str, target_dir="."):
    """Génère la structure de base du projet Django."""
    
    is_api = (project_type == "api")
    cwd = Path(target_dir).resolve()
    
    # On crée le dossier cible s'il n'existe pas
    cwd.mkdir(parents=True, exist_ok=True)
    
    console.print(f"🚀 Création du projet Django '{project_name}'...")
    
    # 1. Création des répertoires physiques
    dirs_to_create = [
        cwd / "apps",
        cwd / "templates",  # Création du dossier templates à la racine du projet
        cwd / "requirements",
        cwd / project_name,
        cwd / project_name / "settings"
    ]
    
    for directory in dirs_to_create:
        directory.mkdir(parents=True, exist_ok=True)
        # On ne met pas d'init.py dans templates ni requirements
        if directory.name not in ["templates", "requirements"]:
            (directory / "__init__.py").touch()

    # 2. Configuration de l'environnement Jinja2
    maker_dir = Path(__file__).resolve().parent.parent
    template_dir = maker_dir / "templates" / "project"
    
    if not template_dir.exists():
        console.print(f"[bold red]❌ Dossier de templates introuvable: {template_dir}[/bold red]")
        return False
        
    env = Environment(loader=FileSystemLoader(str(template_dir)))
    
    context = {
        "project_name": project_name,
        "is_api": is_api,
        "random_string": generate_random_secret_key()
    }
    
    # --- 3. Génération des settings ---
    settings_dir = cwd / project_name / "settings"
    try:
        base_tpl = env.get_template("config/settings/base.py.jinja2")
        with open(settings_dir / "base.py", "w", encoding="utf-8") as f:
            f.write(base_tpl.render(context))
    except Exception as e:
        console.print(f"[red]Erreur lors de la génération de base.py: {e}[/red]")
        
    with open(settings_dir / "dev.py", "w", encoding="utf-8") as f:
        f.write("from .base import *\n\nDEBUG = True\n")
        
    with open(settings_dir / "prod.py", "w", encoding="utf-8") as f:
        f.write("from .base import *\n\nDEBUG = False\nALLOWED_HOSTS = ['*']\n")
    
    try:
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
            
        # --- Génération des Requirements ---
        try:
            req_base = env.get_template("requirements/base.txt.jinja2")
            with open(cwd / "requirements" / "base.txt", "w", encoding="utf-8") as f:
                f.write(req_base.render(context))
                
            req_dev = env.get_template("requirements/dev.txt.jinja2")
            with open(cwd / "requirements" / "dev.txt", "w", encoding="utf-8") as f:
                f.write(req_dev.render(context))
        except Exception:
            # Fallback de sécurité si les templates requirements n'existent pas encore
            with open(cwd / "requirements" / "base.txt", "w", encoding="utf-8") as f:
                f.write("Django>=5.0\npython-dotenv>=1.0.0\n")
            with open(cwd / "requirements" / "dev.txt", "w", encoding="utf-8") as f:
                f.write("-r base.txt\n")

    except Exception as e:
        console.print(f"[bold red]❌ Erreur lors de la génération des fichiers principaux: {e}[/bold red]")
        return False

    # --- 7. Génération de views.py (Page d'accueil) ---
    try:
        views_tpl = env.get_template("config/views.py.jinja2")
        with open(cwd / project_name / "views.py", "w", encoding="utf-8") as f:
            f.write(views_tpl.render(context))
    except Exception as e:
        console.print(f"[yellow]⚠️ config/views.py.jinja2 non trouvé. Génération d'une vue par défaut.[/yellow]")
        # Création de sécurité si le template n'existe pas
        with open(cwd / project_name / "views.py", "w", encoding="utf-8") as f:
            f.write("from django.shortcuts import render\n\ndef home(request):\n    return render(request, 'home.html')\n")

    # --- 8. Génération du HTML (base.html et home.html) Si Web App ---
    if not is_api:
        templates_dir = cwd / "templates"
        templates_dir.mkdir(parents=True, exist_ok=True)
        try:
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
            console.print(f"[yellow]⚠️ Templates HTML introuvables. Génération de fichiers par défaut.[/yellow]")
            # Fallback : Création des HTML même si les templates manquent dans dj-maker
            with open(templates_dir / "base.html", "w", encoding="utf-8") as f:
                f.write(f"<!DOCTYPE html>\n<html>\n<head>\n<title>{project_name}</title>\n</head>\n<body>\n{% block content %}{% endblock %}\n</body>\n</html>")
            with open(templates_dir / "home.html", "w", encoding="utf-8") as f:
                f.write("{% extends 'base.html' %}\n{% block content %}\n<h1>Bienvenue sur " + project_name + " Web</h1>\n{% endblock %}")

    # --- 9. Sauvegarde de la configuration du projet ---
    config_data = {
        "is_api": is_api,
        "project_name": project_name
    }
    with open(cwd / ".djmaker.json", "w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=4)
        
    console.print(f"   [dim]Configuration sauvegardée dans .djmaker.json (Mode API: {is_api})[/dim]")

    # --- 10. Création automatique de l'environnement virtuel (venv) ---
    console.print("📦 Création de l'environnement virtuel (venv)...")
    venv_dir = cwd / "venv"
    venv.create(venv_dir, with_pip=True)
    
    # Détermination du chemin de l'exécutable Python dans le venv selon l'OS
    if os.name == 'nt':  # Windows
        pip_exe = venv_dir / "Scripts" / "pip.exe"
    else:  # macOS / Linux
        pip_exe = venv_dir / "bin" / "pip"

    # --- 11. Installation des dépendances dans le venv ---
    console.print("⏳ Installation des dépendances de développement (cela peut prendre un moment)...")
    try:
        req_file = cwd / "requirements" / "dev.txt"
        subprocess.run([str(pip_exe), "install", "-r", str(req_file)], check=True, capture_output=True)
        console.print("✅ Dépendances installées avec succès !")
    except subprocess.CalledProcessError as e:
        console.print(f"[red]⚠️ L'installation des dépendances a échoué.[/red]")
        console.print(f"Erreur pip : {e.stderr.decode('utf-8')}")

    return True
