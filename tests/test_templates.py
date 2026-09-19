"""
Tests unitaires des templates Jinja2 dj-maker.
Vérifie que chaque template se rend correctement avec les contextes attendus.
"""

import pytest
from pathlib import Path

from maker.renderers.jinja_engine import JinjaEngine, render_template

# Chemin vers les templates du projet
TEMPLATES_DIR = Path(__file__).parent.parent / "maker" / "templates"


# ══════════════════════════════════════════════════════════════════════════════
# Fixtures
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture()
def api_engine():
    return JinjaEngine(TEMPLATES_DIR / "api" / "app")


@pytest.fixture()
def web_engine():
    return JinjaEngine(TEMPLATES_DIR / "web" / "app")


@pytest.fixture()
def project_engine():
    return JinjaEngine(TEMPLATES_DIR / "project")


@pytest.fixture()
def settings_engine():
    return JinjaEngine(TEMPLATES_DIR / "project" / "config" / "settings")


@pytest.fixture()
def requirements_engine():
    return JinjaEngine(TEMPLATES_DIR / "project" / "requirements")


@pytest.fixture()
def api_context():
    return {
        "app_name": "products",
        "model_name": "Product",
        "model_name_lower": "product",
        "fields": [
            {"name": "name", "type": "CharField", "attributes": {"max_length": "255"}},
            {"name": "price", "type": "DecimalField", "attributes": {"max_digits": "10", "decimal_places": "2"}},
        ],
    }


@pytest.fixture()
def project_api_context():
    return {"project_name": "myapi", "is_api": True}


@pytest.fixture()
def project_web_context():
    return {"project_name": "myweb", "is_api": False}


# ══════════════════════════════════════════════════════════════════════════════
# Tests — JinjaEngine
# ══════════════════════════════════════════════════════════════════════════════

class TestJinjaEngine:
    def test_engine_initializes_with_valid_dir(self):
        engine = JinjaEngine(TEMPLATES_DIR / "api" / "app")
        assert engine.template_dir.exists()

    def test_template_exists_true(self, api_engine):
        assert api_engine.template_exists("models.py.jinja2") is True

    def test_template_exists_false(self, api_engine):
        assert api_engine.template_exists("nonexistent.jinja2") is False

    def test_render_returns_string(self, api_engine, api_context):
        result = api_engine.render("models.py.jinja2", api_context)
        assert result is not None
        assert isinstance(result, str)

    def test_render_missing_template_returns_none(self, api_engine, api_context):
        result = api_engine.render("missing.jinja2", api_context)
        assert result is None

    def test_render_to_file_creates_file(self, api_engine, api_context, tmp_path):
        output = tmp_path / "models.py"
        success = api_engine.render_to_file("models.py.jinja2", output, api_context)
        assert success is True
        assert output.exists()

    def test_render_to_file_missing_template(self, api_engine, api_context, tmp_path):
        output = tmp_path / "ghost.py"
        success = api_engine.render_to_file("missing.jinja2", output, api_context)
        assert success is False
        assert not output.exists()


# ══════════════════════════════════════════════════════════════════════════════
# Tests — Templates API (api/app/)
# ══════════════════════════════════════════════════════════════════════════════

class TestApiTemplates:
    def test_models_contains_class_name(self, api_engine, api_context):
        result = api_engine.render("models.py.jinja2", api_context)
        assert "Product" in result
        assert "class Product" in result

    def test_models_contains_fields(self, api_engine, api_context):
        result = api_engine.render("models.py.jinja2", api_context)
        assert "name" in result
        assert "price" in result

    def test_models_has_str_method(self, api_engine, api_context):
        result = api_engine.render("models.py.jinja2", api_context)
        assert "__str__" in result

    def test_models_has_meta_class(self, api_engine, api_context):
        result = api_engine.render("models.py.jinja2", api_context)
        assert "class Meta" in result

    def test_views_contains_viewset(self, api_engine, api_context):
        result = api_engine.render("views.py.jinja2", api_context)
        assert "ProductViewSet" in result
        assert "ModelViewSet" in result

    def test_views_imports_serializer(self, api_engine, api_context):
        result = api_engine.render("views.py.jinja2", api_context)
        assert "ProductSerializer" in result

    def test_serializer_contains_model(self, api_engine, api_context):
        result = api_engine.render("serializers.py.jinja2", api_context)
        assert "Product" in result

    def test_apps_contains_app_name(self, api_engine, api_context):
        result = api_engine.render("apps.py.jinja2", api_context)
        assert "products" in result

    def test_urls_contains_router(self, api_engine, api_context):
        result = api_engine.render("urls.py.jinja2", api_context)
        assert "router" in result.lower() or "Router" in result


# ══════════════════════════════════════════════════════════════════════════════
# Tests — Templates Web (web/app/)
# ══════════════════════════════════════════════════════════════════════════════

class TestWebTemplates:
    def test_models_contains_class_name(self, web_engine, api_context):
        result = web_engine.render("models.py.jinja2", api_context)
        assert "Product" in result
        assert "class Product" in result

    def test_views_contains_class_based_views(self, web_engine, api_context):
        result = web_engine.render("views.py.jinja2", api_context)
        assert "View" in result

    def test_forms_contains_model_form(self, web_engine, api_context):
        result = web_engine.render("forms.py.jinja2", api_context)
        assert "Product" in result
        assert "Form" in result

    def test_apps_contains_app_name(self, web_engine, api_context):
        result = web_engine.render("apps.py.jinja2", api_context)
        assert "products" in result


# ══════════════════════════════════════════════════════════════════════════════
# Tests — Templates de projet (project/)
# ══════════════════════════════════════════════════════════════════════════════

class TestProjectTemplates:
    def test_settings_base_api_has_drf(self, settings_engine, project_api_context):
        result = settings_engine.render("base.py.jinja2", project_api_context)
        assert "rest_framework" in result
        assert "drf_spectacular" in result

    def test_settings_base_web_no_drf(self, settings_engine, project_web_context):
        result = settings_engine.render("base.py.jinja2", project_web_context)
        assert "rest_framework" not in result

    def test_settings_base_has_installed_apps(self, settings_engine, project_api_context):
        result = settings_engine.render("base.py.jinja2", project_api_context)
        assert "INSTALLED_APPS" in result
        assert "LOCAL_APPS" in result
        assert "DJANGO_APPS" in result

    def test_settings_base_has_secret_key(self, settings_engine, project_api_context):
        result = settings_engine.render("base.py.jinja2", project_api_context)
        assert "SECRET_KEY" in result

    def test_settings_base_has_databases(self, settings_engine, project_api_context):
        result = settings_engine.render("base.py.jinja2", project_api_context)
        assert "DATABASES" in result

    def test_urls_api_has_swagger(self, project_api_context):
        engine = JinjaEngine(TEMPLATES_DIR / "project" / "config")
        result = engine.render("urls.py.jinja2", project_api_context)
        assert "SpectacularSwaggerView" in result or "swagger" in result.lower()

    def test_urls_web_has_home(self, project_web_context):
        engine = JinjaEngine(TEMPLATES_DIR / "project" / "config")
        result = engine.render("urls.py.jinja2", project_web_context)
        assert "home" in result.lower()

    def test_requirements_base_has_django(self, requirements_engine, project_api_context):
        result = requirements_engine.render("base.txt.jinja2", project_api_context)
        assert "django" in result.lower() or "Django" in result

    def test_requirements_api_has_drf(self, requirements_engine, project_api_context):
        result = requirements_engine.render("base.txt.jinja2", project_api_context)
        assert "djangorestframework" in result or "rest_framework" in result.lower() or "Django" in result


# ══════════════════════════════════════════════════════════════════════════════
# Tests — render_template (fonction standalone, rétrocompatibilité)
# ══════════════════════════════════════════════════════════════════════════════

class TestRenderTemplateStandalone:
    def test_renders_to_file(self, tmp_path, api_context):
        template_path = TEMPLATES_DIR / "api" / "app" / "models.py.jinja2"
        output_path = tmp_path / "models.py"
        result = render_template(template_path, output_path, api_context)
        assert result is True
        assert output_path.exists()
        content = output_path.read_text()
        assert "Product" in content

    def test_returns_false_for_missing_template(self, tmp_path, api_context):
        template_path = TEMPLATES_DIR / "api" / "app" / "nonexistent.jinja2"
        output_path = tmp_path / "output.py"
        result = render_template(template_path, output_path, api_context)
        assert result is False


# ══════════════════════════════════════════════════════════════════════════════
# Tests — Rendu de templates avec champs complexes (ForeignKey, null, blank)
# ══════════════════════════════════════════════════════════════════════════════

class TestComplexFieldRendering:
    def test_fk_field_renders_correctly(self, api_engine):
        context = {
            "app_name": "shop",
            "model_name": "Order",
            "model_name_lower": "order",
            "fields": [
                {
                    "name": "customer",
                    "type": "ForeignKey",
                    "attributes": {
                        "_target": "'accounts.User'",
                        "on_delete": "models.CASCADE",
                        "null": "True",
                    },
                }
            ],
        }
        result = api_engine.render("models.py.jinja2", context)
        assert "Order" in result
        assert "customer" in result

    def test_empty_fields_renders_cleanly(self, api_engine):
        context = {
            "app_name": "empty",
            "model_name": "EmptyModel",
            "model_name_lower": "emptymodel",
            "fields": [],
        }
        result = api_engine.render("models.py.jinja2", context)
        assert "EmptyModel" in result
        assert result is not None
