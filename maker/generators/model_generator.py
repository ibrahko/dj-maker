import os
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from rich.console import Console

console = Console()

def generate_crud(app_name: str, model_data: dict, is_api: bool = True):
    """
    Injecte le nouveau modèle dans l'app et génère son CRUD complet 
    (API ou Web) selon la configuration.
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

    # Sécurisation du contexte : on s'assure d'avoir toujours les bons noms de modèles
    m_name = model_data.get('model_name', '')
    m_lower = model_data.get('model_name_lower') or m_name.lower()

    context = {
        "app_name": app_name.lower(),
        "model_name": m_name,
        "model_name_lower": m_lower,
        "fields": model_data.get('fields', [])
    }

    console.print(f"[dim]⏳ Génération CRUD pour le modèle '{m_name}' dans l'app '{app_name}'...[/dim]")

    # -------------------------------------------------------------------
    # 1. Ajout au models.py
    # -------------------------------------------------------------------
    try:
        model_tpl = env.get_template("models.py.jinja2")
        with open(app_dir / "models.py", "a", encoding="utf-8") as f:
            f.write("\n" + model_tpl.render(context) + "\n")
    except Exception as e:
        console.print(f"[red]❌ Erreur création models.py: {e}[/red]")
        return False

    # -------------------------------------------------------------------
    # MODE API (DRF)
    # -------------------------------------------------------------------
    if is_api:
        files_to_append = {
            "serializers.py": "serializers.py.jinja2",
            "services.py": "services.py.jinja2",
            "views.py": "views.py.jinja2"
        }
        
        for filename, template_name in files_to_append.items():
            try:
                tpl = env.get_template(template_name)
                with open(app_dir / filename, "a", encoding="utf-8") as f:
                    f.write("\n" + tpl.render(context) + "\n")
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
                with open(url_file, "r", encoding="utf-8") as f:
                    content = f.read()

                # Gestion propre de l'import dynamique du ViewSet
                if "from .views import" in content:
                    if f"{m_name}ViewSet" not in content:
                        # Ajoute proprement le nouveau ViewSet dans la liste des imports
                        parts = content.split("from .views import ", 1)
                        if len(parts) == 2:
                            content = f"{parts[0]}from .views import {m_name}ViewSet, {parts[1]}"
                else:
                    content = f"from .views import {m_name}ViewSet\n" + content

                # Gestion propre du routeur dynamique
                router_line = f"router.register(r'{m_lower}s', {m_name}ViewSet, basename='{m_lower}')"
                
                if router_line not in content:
                    content = content.replace("urlpatterns = [", f"{router_line}\n\nurlpatterns = [")

                with open(url_file, "w", encoding="utf-8") as f:
                    f.write(content)
                    
        except Exception as e:
            console.print(f"[yellow]⚠️ Impossible de configurer urls.py API: {e}[/yellow]")

    # -------------------------------------------------------------------
    # MODE WEB (Templates HTML + CBV)
    # -------------------------------------------------------------------
    else:
        files_to_append = {
            "forms.py": "forms.py.jinja2",
            "views.py": "views.py.jinja2"
        }
        
        for filename, template_name in files_to_append.items():
            try:
                tpl = env.get_template(template_name)
                with open(app_dir / filename, "a", encoding="utf-8") as f:
                    f.write("\n" + tpl.render(context) + "\n")
            except Exception:
                pass

        # Mise à jour de urls.py pour WEB (paths standards Django)
        url_file = app_dir / "urls.py"
        try:
            url_tpl = env.get_template("urls.py.jinja2")
            
            if not url_file.exists() or os.path.getsize(url_file) < 20:
                with open(url_file, "w", encoding="utf-8") as f:
                    f.write(url_tpl.render(context))
            else:
                with open(url_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    
                paths = (
                    f"    path('{m_lower}s/', views.{m_name}ListView.as_view(), name='{m_lower}-list'),\n"
                    f"    path('{m_lower}s/<int:pk>/', views.{m_name}DetailView.as_view(), name='{m_lower}-detail'),\n"
                    f"    path('{m_lower}s/create/', views.{m_name}CreateView.as_view(), name='{m_lower}-create'),\n"
                    f"    path('{m_lower}s/<int:pk>/update/', views.{m_name}UpdateView.as_view(), name='{m_lower}-update'),\n"
                    f"    path('{m_lower}s/<int:pk>/delete/', views.{m_name}DeleteView.as_view(), name='{m_lower}-delete'),\n"
                )
                
                if f"{m_name}ListView" not in content:
                    content = content.replace("urlpatterns = [", f"urlpatterns = [\n{paths}")
                    
                with open(url_file, "w", encoding="utf-8") as f:
                    f.write(content)
                    
        except Exception as e:
            console.print(f"[yellow]⚠️ Impossible de configurer urls.py WEB: {e}[/yellow]")

        # Génération des templates HTML (list, form, detail, confirm_delete)
        html_dir = app_dir / "templates" / context["app_name"]
        html_dir.mkdir(parents=True, exist_ok=True)
        
        html_templates = {
            f"{m_lower}_list.html": "list.html.jinja2",
            f"{m_lower}_form.html": "form.html.jinja2",
            f"{m_lower}_detail.html": "detail.html.jinja2",
            f"{m_lower}_confirm_delete.html": "confirm_delete.html.jinja2"
        }
        
        for output_name, tpl_name in html_templates.items():
            try:
                tpl = env.get_template(f"templates/{tpl_name}")
                with open(html_dir / output_name, "w", encoding="utf-8") as f:
                    f.write(tpl.render(context))
            except Exception as e:
                console.print(f"[bold red]❌ Erreur lors de la génération de {output_name}: {e}[/bold red]")

    console.print(f"[bold green]✅ CRUD {'API' if is_api else 'Web'} de '{m_name}' généré ![/bold green]")
    return True