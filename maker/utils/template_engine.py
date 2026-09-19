import os
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

def render_template(template_path, output_path, context):
    """
    Prend un fichier Jinja2 (.jinja2), le compile avec le contexte (variables),
    et sauvegarde le résultat dans le fichier de destination.
    """
    template_path = Path(template_path)
    output_path = Path(output_path)
    
    # 1. On sépare le dossier du fichier template
    template_dir = template_path.parent
    template_name = template_path.name
    
    # 2. On configure l'environnement Jinja2
    # trim_blocks=True permet d'éviter les lignes vides quand on utilise des {% if %}
    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        trim_blocks=True,
        lstrip_blocks=True
    )
    
    # 3. On charge le template
    try:
        template = env.get_template(template_name)
    except Exception as e:
        print(f"❌ Erreur lors du chargement du template '{template_name}': {e}")
        return False
        
    # 4. On génère le texte avec les variables (le context)
    rendered_content = template.render(context)
    
    # 5. On crée les dossiers de destination s'ils n'existent pas
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 6. On écrit le résultat final dans le fichier (ex: base.py)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(rendered_content)
        
    return True