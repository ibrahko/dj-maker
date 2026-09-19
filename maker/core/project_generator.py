import os
import shutil
import venv
import subprocess
from pathlib import Path
from maker.utils.template_engine import render_template

def generate_project(project_name, project_type, target_dir=".", db_config=None):
    """Génère la structure de base du projet Django."""

    project_path = Path(target_dir) / project_name

    if project_path.exists():
        print(f"❌ Le dossier {project_name} existe déjà.")
        return False

    if db_config is None:
        db_config = {"db_type": "sqlite", "db_name": project_name,
                     "db_user": "", "db_password": "", "db_host": "localhost", "db_port": ""}

    print(f"🚀 Création du projet Django '{project_name}'...")

    # 1. Création de l'arborescence de base
    folders = [
        "apps/core",
        "apps/common",
        "config/settings",
        "requirements",
        "templates",
        "static/css",
        "static/js",
        "static/images",
        "media",
    ]

    for folder in folders:
        (project_path / folder).mkdir(parents=True, exist_ok=True)

    # Variables pour les templates
    is_api = (project_type == "api")
    db_type = db_config.get("db_type", "sqlite")
    context = {
        "project_name": project_name,
        "is_api": is_api,
        "db_type": db_type,
        "db_name": db_config.get("db_name", project_name),
        "db_user": db_config.get("db_user", ""),
        "db_password": db_config.get("db_password", ""),
        "db_host": db_config.get("db_host", "localhost"),
        "db_port": db_config.get("db_port", ""),
        "use_postgresql": db_type == "postgresql",
        "use_mysql": db_type == "mysql",
        "use_sqlite": db_type == "sqlite",
    }
    
    # 2. Génération des fichiers à partir des templates
    template_dir = Path(__file__).parent.parent / "templates" / "project"
    
    # --- Configuration (settings, urls, wsgi, asgi) ---
    render_template(template_dir / "config" / "settings" / "base.py.jinja2", 
                    project_path / "config" / "settings" / "base.py", context)
    render_template(template_dir / "config" / "settings" / "dev.py.jinja2", 
                    project_path / "config" / "settings" / "dev.py", context)
    render_template(template_dir / "config" / "settings" / "prod.py.jinja2", 
                    project_path / "config" / "settings" / "prod.py", context)
    render_template(template_dir / "config" / "settings" / "__init__.py.jinja2", 
                    project_path / "config" / "settings" / "__init__.py", context)
    
    render_template(template_dir / "config" / "urls.py.jinja2", project_path / "config" / "urls.py", context)
    render_template(template_dir / "config" / "wsgi.py.jinja2", project_path / "config" / "wsgi.py", context)
    render_template(template_dir / "config" / "asgi.py.jinja2", project_path / "config" / "asgi.py", context)
    # config/views.py (page d'accueil, uniquement utile en mode Web mais genere dans tous les cas)
    render_template(template_dir / "config" / "views.py.jinja2", project_path / "config" / "views.py", context)
    
    # --- Fichiers Racine ---
    render_template(template_dir / "manage.py.jinja2", project_path / "manage.py", context)
    render_template(template_dir / ".env.jinja2", project_path / ".env", context)
    render_template(template_dir / ".gitignore.jinja2", project_path / ".gitignore", context)
    
    # --- Requirements (Nouveau) ---
    render_template(template_dir / "requirements" / "base.txt.jinja2", project_path / "requirements" / "base.txt", context)
    render_template(template_dir / "requirements" / "dev.txt.jinja2", project_path / "requirements" / "dev.txt", context)
    render_template(template_dir / "requirements" / "prod.txt.jinja2", project_path / "requirements" / "prod.txt", context)
    
    # 3. Création automatique de l'environnement virtuel (venv)
    print("📦 Création de l'environnement virtuel (venv)...")
    venv_dir = project_path / "venv"
    venv.create(venv_dir, with_pip=True)
    
    # Détermination du chemin de l'exécutable Python dans le venv selon l'OS
    if os.name == 'nt':  # Windows
        venv_python = venv_dir / "Scripts" / "python.exe"
        pip_exe = venv_dir / "Scripts" / "pip.exe"
    else:  # macOS / Linux
        venv_python = venv_dir / "bin" / "python"
        pip_exe = venv_dir / "bin" / "pip"

    # 4. Installation des dépendances dans le venv
    print("⏳ Installation des dépendances de développement (cela peut prendre un moment)...")
    try:
        req_file = project_path / "requirements" / "dev.txt"
        subprocess.run([str(pip_exe), "install", "-r", str(req_file)], check=True, capture_output=True)
        print("✅ Dépendances installées avec succès !")
    except subprocess.CalledProcessError as e:
        print(f"⚠️ Le venv a été créé, mais l'installation des dépendances a échoué.")
        print(f"Erreur pip : {e.stderr.decode('utf-8', errors='replace')}")

    # 5. Installation de l'adaptateur de base de données si nécessaire
    db_adapter = None
    if db_type == "postgresql":
        db_adapter = "psycopg2-binary"
        print("🐘 Installation de l'adaptateur PostgreSQL (psycopg2-binary)...")
    elif db_type == "mysql":
        db_adapter = "mysqlclient"
        print("🐬 Installation de l'adaptateur MySQL (mysqlclient)...")

    if db_adapter:
        try:
            subprocess.run([str(pip_exe), "install", db_adapter], check=True, capture_output=True)
            print(f"✅ {db_adapter} installé.")
        except subprocess.CalledProcessError:
            print(f"⚠️ Impossible d'installer {db_adapter} automatiquement.")
            print(f"   Lance manuellement : pip install {db_adapter}")
    
    # (Tu peux garder ici tes autres scripts comme init_accounts ou init_dashboard)
    
    print(f"\n🎉 Projet {project_name} généré avec succès !")
    print(f"\n👉 Pour commencer :")
    print(f"cd {project_name}")
    if os.name == 'nt':
        print(f"venv\\Scripts\\activate")
    else:
        print(f"source venv/bin/activate")
    print(f"python manage.py migrate")
    print(f"python manage.py runserver")
    
    return True