"""
Moteur de rendu Jinja2 pour les templates dj-maker.
"""
from pathlib import Path
from typing import Optional

from jinja2 import Environment, FileSystemLoader, TemplateNotFound, StrictUndefined


class JinjaEngine:
    """Encapsule un environnement Jinja2 lié à un dossier de templates."""

    def __init__(self, template_dir: Path):
        self.template_dir = Path(template_dir)
        self._env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
        )

    def template_exists(self, template_name: str) -> bool:
        try:
            self._env.get_template(template_name)
            return True
        except TemplateNotFound:
            return False

    def render(self, template_name: str, context: dict) -> Optional[str]:
        """Rend un template et retourne le contenu sous forme de string."""
        if template_name is None:
            return None
        try:
            tpl = self._env.get_template(template_name)
            return tpl.render(**context)
        except TemplateNotFound:
            return None
        except Exception as exc:
            raise RuntimeError(
                f"Erreur lors du rendu de '{template_name}': {exc}"
            ) from exc

    def render_to_file(
        self, template_name: str, output_path: Path, context: dict
    ) -> bool:
        """Rend un template et écrit le résultat dans output_path."""
        content = self.render(template_name, context)
        if content is None:
            return False
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding="utf-8")
        return True


def render_template(template_path: Path, output_path: Path, context: dict) -> bool:
    """
    Fonction standalone pour la compatibilité avec core/project_generator.py.
    template_path : chemin absolu vers le fichier .jinja2
    output_path   : chemin de destination
    context       : dict de variables Jinja2
    """
    if not template_path.exists():
        return False
    engine = JinjaEngine(template_path.parent)
    return engine.render_to_file(template_path.name, output_path, context)
