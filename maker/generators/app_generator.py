import os
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from rich.console import Console

console = Console()

def generate_app(app_name: str, is_api: bool = True):
    """Génère l'arborescence et les fichiers d'une nouvelle application Django."""
    
    cwd = Path.cwd()
    app_dir = cwd / "apps" / app_name.lower()
    
    if app_dir.exists():
        console.print(f"[bold red]❌ L'application {app_name} existe déjà ![/bold red]")
        return False
        
    # 1. Création du dossier de l'app et du dossier migrations
    app_dir.mkdir(parents=True, exist_ok=True)
    (app_dir / "__init__.py").touch()
    
    # ---> NOUVEAU: Création automatique du dossier migrations <---
    migrations_dir = app_dir / "migrations"
    migrations_dir.mkdir(parents=True, exist_ok=True)
    (migrations_dir / "__init__.py").touch()
    
    # 2. Configuration Jinja
    maker_dir = Path(__file__).resolve().parent.parent
    folder_type = "api" if is_api else "web"
    template_dir = maker_dir / "templates" / folder_type / "app"
    
    if not template_dir.exists():
        template_dir.mkdir(parents=True, exist_ok=True)
        
    env = Environment(loader=FileSystemLoader(str(template_dir)))
    
    context = {
        "app_name": app_name.lower()
    }
    
    # 3. Séparation stricte des fichiers API vs Web
    if is_api:
        files_to_generate = {
            "apps.py.jinja2": "apps.py",
            "urls.py.jinja2": "urls.py",
            "services.py.jinja2": "services.py",
        }
        standard_files = ["admin.py", "models.py", "views.py", "serializers.py", "permissions.py", "tests.py"]
    else:
        files_to_generate = {
            "apps.py.jinja2": "apps.py",
            "urls.py.jinja2": "urls.py",
        }
        # Pas de serializers ni de permissions en Web ! On ajoute forms.py.
        standard_files = ["admin.py", "models.py", "views.py", "forms.py", "tests.py"]
        
        # On prépare le dossier de templates HTML pour la vue Web
        html_dir = app_dir / "templates" / app_name.lower()
        html_dir.mkdir(parents=True, exist_ok=True)
    
    # Création des fichiers standards vides
    for file in standard_files:
        (app_dir / file).touch()
    
    # 4. Rendu des templates existants
    for template_name, output_name in files_to_generate.items():
        try:
            template = env.get_template(template_name)
            with open(app_dir / output_name, "w", encoding="utf-8") as f:
                f.write(template.render(context))
        except Exception as e:
            pass

    # ---> Auto-enregistrement de l'app <---
    register_app_in_settings(app_name.lower())

    # ---> Auto-enregistrement des URLs <---
    register_url_in_project(app_name.lower(), is_api=is_api)

    return True

def register_app_in_settings(app_name: str):
    """Cherche le fichier base.py et ajoute l'application dans LOCAL_APPS."""
    cwd = Path.cwd()
    
    base_py_path = None
    for path in cwd.glob("*/settings/base.py"):
        base_py_path = path
        break
        
    if not base_py_path:
        console.print("[yellow]⚠️ Impossible de trouver base.py pour l'auto-enregistrement.[/yellow]")
        return

    with open(base_py_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    new_lines = []
    app_entry = f"    'apps.{app_name}',\n"

    for line in lines:
        new_lines.append(line)
        if line.strip().startswith("LOCAL_APPS = ["):
            new_lines.append(app_entry)

    with open(base_py_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

def register_url_in_project(app_name: str, is_api: bool = True):
    """
    Cherche le urls.py principal du projet et y insère la route de l'application.
    """
    cwd = Path.cwd()
    
    urls_py_path = None
    for path in cwd.glob("*/urls.py"):
        if "apps" not in path.parts:
            urls_py_path = path
            break
            
    if not urls_py_path:
        console.print("[yellow]⚠️ Impossible de trouver le urls.py principal pour enregistrer la route.[/yellow]")
        return

    with open(urls_py_path, "r", encoding="utf-8") as f:
        content = f.read()

    if f"'{app_name}.urls'" in content or f"'apps.{app_name}.urls'" in content:
        return

    prefix = "api/" if is_api else ""
    route_line = f"    path('{prefix}{app_name}/', include('apps.{app_name}.urls', namespace='{app_name}')),\n"

    lines = content.split('\n')
    new_lines = []
    
    for i, line in enumerate(lines):
        new_lines.append(line)
        if line.strip().startswith("urlpatterns = ["):
            new_lines.append(route_line)

    final_content = '\n'.join(new_lines)
    
    if "include" not in final_content and "from django.urls import" in final_content:
        final_content = final_content.replace("from django.urls import path", "from django.urls import path, include")

    with open(urls_py_path, "w", encoding="utf-8") as f:
        f.write(final_content)
        
    console.print(f"   [dim]Routes enregistrées dans le fichier urls.py principal.[/dim]")