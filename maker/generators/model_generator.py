import os
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from rich.console import Console

console = Console()

def generate_crud(app_name: str, model_data: dict, is_api: bool = True):
    """
    Injecte le nouveau modèle dans l'app et génère son CRUD complet 
    (API ou Web selon la configuration).
    """
    cwd = Path.cwd()
    app_dir = cwd / "apps" / app_name.lower()
    
    if not app_dir.exists():
        console.print(f"[bold red]❌ L'application '{app_name}' n'existe pas.[/bold red]")
        return False
        
    maker_dir = Path(__file__).resolve().parent.parent
    folder_type = "api" if is_api else "web"
    template_dir = maker_dir / "templates" / folder_type / "app"
    
    env = Environment(loader=FileSystemLoader(str(template_dir)))
    
    # Sécurisation du contexte Jinja2 pour être certain d'avoir les bonnes clés
    context = {
        "app_name": app_name.lower(),
        "model_name": model_data.get("model_name", ""),
        "model_name_lower": model_data.get("model_name_lower", ""),
        "fields": model_data.get("fields", [])
    }
    
    console.print(f"[dim]Génération CRUD pour le modèle '{context['model_name']}' dans l'app '{context['app_name']}'...[/dim]")

    # -------------------------------------------------------------------
    # 1. GÉNÉRATION DU MODELS.PY (Commun à Web et API)
    # -------------------------------------------------------------------
    try:
        model_tpl = env.get_template("models.py.jinja2")
        with open(app_dir / "models.py", "a", encoding="utf-8") as f:
            f.write("\n\n" + model_tpl.render(context))
    except Exception as e:
        console.print(f"[red]Erreur création models.py: {e}[/red]")

    # -------------------------------------------------------------------
    # 2. LOGIQUE SPÉCIFIQUE (API vs WEB)
    # -------------------------------------------------------------------
    if is_api:
        # === MODE API (DRF) ===
        files_to_append = {
            "serializers.py": "serializers.py.jinja2",
            "services.py": "services.py.jinja2",
            "views.py": "views.py.jinja2"
        }
        
        for filename, template_name in files_to_append.items():
            try:
                tpl = env.get_template(template_name)
                with open(app_dir / filename, "a", encoding="utf-8") as f:
                    f.write("\n\n" + tpl.render(context))
            except Exception:
                pass

        # Mise à jour de urls.py pour API (Routeur DRF)
        url_file = app_dir / "urls.py"
        try:
            url_tpl = env.get_template("urls.py.jinja2")
            if not url_file.exists() or os.path.getsize(url_file) < 20:
                with open(url_file, "w", encoding="utf-8") as f:
                    f.write(url_tpl.render(context))
            else:
                with open(url_file, "r+", encoding="utf-8") as f:
                    content = f.read()
                    if "from .views import" in content:
                        content = content.replace("from .views import ", f"from .views import {context['model_name']}ViewSet, ")
                    else:
                        content = f"from .views import {context['model_name']}ViewSet\n" + content
                    
                    router_line = f"router.register(r'{context['model_name_lower']}s', {context['model_name']}ViewSet, basename='{context['model_name_lower']}')\n"
                    content = content.replace("urlpatterns = [", f"{router_line}\nurlpatterns = [")
                    
                    f.seek(0)
                    f.write(content)
                    f.truncate()
        except Exception as e:
            console.print(f"[yellow]⚠️ Impossible de configurer urls.py (API): {e}[/yellow]")

    else:
        # === MODE WEB (Templates HTML + CBV) ===
        files_to_append = {
            "forms.py": "forms.py.jinja2",
            "views.py": "views.py.jinja2"
        }
        
        for filename, template_name in files_to_append.items():
            try:
                tpl = env.get_template(template_name)
                with open(app_dir / filename, "a", encoding="utf-8") as f:
                    f.write("\n\n" + tpl.render(context))
            except Exception:
                pass

        # Mise à jour de urls.py pour WEB (paths standards)
        url_file = app_dir / "urls.py"
        try:
            url_tpl = env.get_template("urls.py.jinja2")
            if not url_file.exists() or os.path.getsize(url_file) < 20:
                with open(url_file, "w", encoding="utf-8") as f:
                    f.write(url_tpl.render(context))
            else:
                with open(url_file, "r+", encoding="utf-8") as f:
                    content = f.read()
                    paths = f"""
    path('{context['model_name_lower']}s/', views.{context['model_name']}ListView.as_view(), name='{context['model_name_lower']}-list'),
    path('{context['model_name_lower']}s/<int:pk>/', views.{context['model_name']}DetailView.as_view(), name='{context['model_name_lower']}-detail'),
    path('{context['model_name_lower']}s/create/', views.{context['model_name']}CreateView.as_view(), name='{context['model_name_lower']}-create'),
    path('{context['model_name_lower']}s/<int:pk>/update/', views.{context['model_name']}UpdateView.as_view(), name='{context['model_name_lower']}-update'),
    path('{context['model_name_lower']}s/<int:pk>/delete/', views.{context['model_name']}DeleteView.as_view(), name='{context['model_name_lower']}-delete'),"""
                    
                    content = content.replace("urlpatterns = [", f"urlpatterns = [{paths}")
                    f.seek(0)
                    f.write(content)
                    f.truncate()
        except Exception as e:
            console.print(f"[yellow]⚠️ Impossible de configurer urls.py (WEB): {e}[/yellow]")

        # -------------------------------------------------------------------
        # 3. CRÉATION DES TEMPLATES HTML
        # -------------------------------------------------------------------
        html_dir = app_dir / "templates" / context['app_name']
        html_dir.mkdir(parents=True, exist_ok=True)
        
        html_templates = {
            f"{context['model_name_lower']}_list.html": "list.html.jinja2",
            f"{context['model_name_lower']}_form.html": "form.html.jinja2",
            f"{context['model_name_lower']}_detail.html": "detail.html.jinja2",
            f"{context['model_name_lower']}_confirm_delete.html": "confirm_delete.html.jinja2"
        }
        
        for output_name, tpl_name in html_templates.items():
            try:
                tpl = env.get_template(f"templates/{tpl_name}")
                with open(html_dir / output_name, "w", encoding="utf-8") as f:
                    f.write(tpl.render(context))
            except Exception as e:
                console.print(f"[bold red]❌ Erreur lors de la génération de {output_name} : {e}[/bold red]")

    console.print(f"\n[bold green]✅ CRUD {'API' if is_api else 'Web'} de '{context['model_name']}' généré ![/bold green]")
    return True