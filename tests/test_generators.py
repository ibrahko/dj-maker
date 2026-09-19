"""
Tests unitaires et d'intégration des générateurs dj-maker.
Chaque test s'exécute dans un répertoire temporaire isolé.
"""

import json
import pytest
from pathlib import Path
from unittest.mock import patch

from maker.generators.app_generator import generate_app, register_app_in_settings, register_url_in_project
from maker.generators.model_generator import generate_crud
from maker.generators.file_writer import (
    write_file, append_file, read_file, touch_file, file_is_empty,
    safe_insert_after, ensure_dir, create_init_files,
)
from maker.utils.validators import (
    validate_project_name, validate_app_name, validate_model_name,
    validate_field_name, validate_fk_target, validate_view_name,
)
from maker.utils.naming import (
    to_snake_case, to_pascal_case, to_camel_case, to_kebab_case,
    to_plural, app_label, model_class_name, url_prefix,
)
from maker.utils.paths import (
    get_apps_dir, get_app_dir, get_settings_base, get_project_urls,
    get_djmaker_config, is_djmaker_project,
)


# ══════════════════════════════════════════════════════════════════════════════
# Fixtures
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture()
def fake_project(tmp_path, monkeypatch):
    """Projet dj-maker minimal pour les tests d'intégration."""
    (tmp_path / "apps").mkdir()
    (tmp_path / "config" / "settings").mkdir(parents=True)
    (tmp_path / "config" / "settings" / "base.py").write_text(
        "LOCAL_APPS = [\n]\n", encoding="utf-8"
    )
    (tmp_path / "config" / "urls.py").write_text(
        "from django.urls import path, include\nurlpatterns = [\n]\n",
        encoding="utf-8",
    )
    (tmp_path / "manage.py").write_text("# manage.py\n", encoding="utf-8")
    (tmp_path / ".djmaker.json").write_text('{"is_api": true}', encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture()
def fake_app(fake_project):
    """Projet avec une app 'blog' déjà générée."""
    app_dir = fake_project / "apps" / "blog"
    app_dir.mkdir(parents=True)
    (app_dir / "__init__.py").touch()
    (app_dir / "migrations").mkdir()
    (app_dir / "migrations" / "__init__.py").touch()
    (app_dir / "models.py").write_text("", encoding="utf-8")
    (app_dir / "views.py").write_text("", encoding="utf-8")
    (app_dir / "serializers.py").write_text("", encoding="utf-8")
    (app_dir / "services.py").write_text("", encoding="utf-8")
    (app_dir / "urls.py").write_text(
        "from django.urls import path\nfrom rest_framework.routers import DefaultRouter\n"
        "router = DefaultRouter()\napp_name = 'blog'\nurlpatterns = router.urls\n",
        encoding="utf-8",
    )
    return fake_project


# ══════════════════════════════════════════════════════════════════════════════
# Tests — utils/validators.py
# ══════════════════════════════════════════════════════════════════════════════

class TestValidateProjectName:
    def test_valid_name(self):
        assert validate_project_name("myproject") is True

    def test_empty_name(self):
        assert validate_project_name("") != True

    def test_name_with_spaces(self):
        assert validate_project_name("my project") != True

    def test_reserved_name(self):
        assert validate_project_name("admin") != True

    def test_python_keyword(self):
        assert validate_project_name("class") != True

    def test_too_long(self):
        assert validate_project_name("a" * 60) != True


class TestValidateAppName:
    def test_valid_lowercase(self):
        assert validate_app_name("products") is True

    def test_uppercase_rejected(self):
        assert validate_app_name("Products") != True

    def test_reserved_name(self):
        assert validate_app_name("admin") != True

    def test_with_underscore(self):
        assert validate_app_name("user_profile") is True


class TestValidateModelName:
    def test_valid_pascal_case(self):
        assert validate_model_name("Article") is True

    def test_lowercase_rejected(self):
        assert validate_model_name("article") != True

    def test_empty(self):
        assert validate_model_name("") != True

    def test_multiword(self):
        assert validate_model_name("UserProfile") is True


class TestValidateFieldName:
    def test_valid(self):
        assert validate_field_name("title") is True

    def test_id_reserved(self):
        assert validate_field_name("id") != True

    def test_pk_reserved(self):
        assert validate_field_name("pk") != True

    def test_empty(self):
        assert validate_field_name("") != True


class TestValidateFkTarget:
    def test_valid_format(self):
        assert validate_fk_target("categorie.Categorie") is True

    def test_missing_dot(self):
        assert validate_fk_target("Categorie") != True

    def test_too_many_dots(self):
        assert validate_fk_target("app.Model.Extra") != True

    def test_invalid_app_name(self):
        assert validate_fk_target("123app.Model") != True


# ══════════════════════════════════════════════════════════════════════════════
# Tests — utils/naming.py
# ══════════════════════════════════════════════════════════════════════════════

class TestNamingUtils:
    def test_to_snake_case_from_pascal(self):
        assert to_snake_case("UserProfile") == "user_profile"

    def test_to_snake_case_already_lower(self):
        assert to_snake_case("article") == "article"

    def test_to_pascal_case(self):
        assert to_pascal_case("user_profile") == "UserProfile"

    def test_to_camel_case(self):
        assert to_camel_case("user_profile") == "userProfile"

    def test_to_kebab_case(self):
        assert to_kebab_case("UserProfile") == "user-profile"

    def test_to_plural_regular(self):
        assert to_plural("article") == "articles"

    def test_to_plural_y_ending(self):
        assert to_plural("category") == "categories"

    def test_app_label(self):
        assert app_label("UserProfile") == "user_profile"

    def test_model_class_name_from_snake(self):
        assert model_class_name("user_profile") == "UserProfile"

    def test_url_prefix_api(self):
        assert url_prefix("products", is_api=True) == "api/products/"

    def test_url_prefix_web(self):
        assert url_prefix("products", is_api=False) == "products/"


# ══════════════════════════════════════════════════════════════════════════════
# Tests — generators/file_writer.py
# ══════════════════════════════════════════════════════════════════════════════

class TestFileWriter:
    def test_write_file_creates_file(self, tmp_path):
        f = tmp_path / "test.txt"
        assert write_file(f, "hello") is True
        assert f.read_text() == "hello"

    def test_write_file_creates_parent_dirs(self, tmp_path):
        f = tmp_path / "deep" / "nested" / "file.py"
        assert write_file(f, "content") is True
        assert f.exists()

    def test_append_file(self, tmp_path):
        f = tmp_path / "test.txt"
        write_file(f, "line1\n")
        append_file(f, "line2\n")
        assert "line1" in f.read_text()
        assert "line2" in f.read_text()

    def test_read_file_returns_content(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("hello", encoding="utf-8")
        assert read_file(f) == "hello"

    def test_read_file_returns_none_for_missing(self, tmp_path):
        assert read_file(tmp_path / "missing.txt") is None

    def test_file_is_empty_for_new_file(self, tmp_path):
        f = tmp_path / "empty.py"
        f.touch()
        assert file_is_empty(f) is True

    def test_file_is_empty_for_missing_file(self, tmp_path):
        assert file_is_empty(tmp_path / "missing.py") is True

    def test_file_not_empty(self, tmp_path):
        f = tmp_path / "code.py"
        f.write_text("print('hello')", encoding="utf-8")
        assert file_is_empty(f) is False

    def test_safe_insert_after(self, tmp_path):
        f = tmp_path / "settings.py"
        f.write_text("LOCAL_APPS = [\n]\n", encoding="utf-8")
        result = safe_insert_after(f, "LOCAL_APPS = [", "    'apps.blog',\n")
        assert result is True
        content = f.read_text()
        assert "'apps.blog'" in content

    def test_safe_insert_after_idempotent(self, tmp_path):
        f = tmp_path / "settings.py"
        f.write_text("LOCAL_APPS = [\n    'apps.blog',\n]\n", encoding="utf-8")
        result = safe_insert_after(f, "LOCAL_APPS = [", "    'apps.blog',\n")
        assert result is False  # déjà présent

    def test_touch_file_creates_file(self, tmp_path):
        f = tmp_path / "new_file.py"
        touch_file(f)
        assert f.exists()

    def test_ensure_dir_creates_nested(self, tmp_path):
        d = tmp_path / "a" / "b" / "c"
        ensure_dir(d)
        assert d.is_dir()

    def test_create_init_files(self, tmp_path):
        d1 = tmp_path / "app1"
        d2 = tmp_path / "app2"
        d1.mkdir()
        d2.mkdir()
        create_init_files(d1, d2)
        assert (d1 / "__init__.py").exists()
        assert (d2 / "__init__.py").exists()


# ══════════════════════════════════════════════════════════════════════════════
# Tests — utils/paths.py
# ══════════════════════════════════════════════════════════════════════════════

class TestPaths:
    def test_get_apps_dir(self, tmp_path):
        assert get_apps_dir(tmp_path) == tmp_path / "apps"

    def test_get_app_dir(self, tmp_path):
        assert get_app_dir("Blog", tmp_path) == tmp_path / "apps" / "blog"

    def test_get_settings_base_found(self, fake_project):
        result = get_settings_base(fake_project)
        assert result is not None
        assert result.name == "base.py"

    def test_get_settings_base_not_found(self, tmp_path):
        assert get_settings_base(tmp_path) is None

    def test_get_project_urls_found(self, fake_project):
        result = get_project_urls(fake_project)
        assert result is not None
        assert result.name == "urls.py"

    def test_is_djmaker_project_true(self, fake_project):
        assert is_djmaker_project(fake_project) is True

    def test_is_djmaker_project_false(self, tmp_path):
        assert is_djmaker_project(tmp_path) is False


# ══════════════════════════════════════════════════════════════════════════════
# Tests d'intégration — generate_app
# ══════════════════════════════════════════════════════════════════════════════

class TestGenerateApp:
    def test_generates_api_app_structure(self, fake_project):
        result = generate_app(app_name="products", is_api=True)
        assert result is True
        app_dir = fake_project / "apps" / "products"
        assert app_dir.exists()
        assert (app_dir / "__init__.py").exists()
        assert (app_dir / "migrations" / "__init__.py").exists()
        assert (app_dir / "models.py").exists()
        assert (app_dir / "views.py").exists()
        assert (app_dir / "serializers.py").exists()
        assert (app_dir / "services.py").exists()

    def test_generates_web_app_structure(self, fake_project):
        result = generate_app(app_name="articles", is_api=False)
        assert result is True
        app_dir = fake_project / "apps" / "articles"
        assert (app_dir / "forms.py").exists()
        assert not (app_dir / "serializers.py").exists()

    def test_registers_app_in_settings(self, fake_project):
        generate_app(app_name="orders", is_api=True)
        base_py = (fake_project / "config" / "settings" / "base.py").read_text()
        assert "'apps.orders'" in base_py

    def test_registers_url_in_project(self, fake_project):
        generate_app(app_name="orders", is_api=True)
        urls_py = (fake_project / "config" / "urls.py").read_text()
        assert "orders" in urls_py

    def test_fails_if_apps_dir_missing(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        result = generate_app(app_name="test", is_api=True)
        assert result is False

    def test_fails_if_app_already_exists(self, fake_project):
        generate_app(app_name="duplicate", is_api=True)
        result = generate_app(app_name="duplicate", is_api=True)
        assert result is False

    def test_no_duplicate_in_settings(self, fake_project):
        generate_app(app_name="catalog", is_api=True)
        generate_app(app_name="catalog2", is_api=True)  # deuxième app différente
        base_py = (fake_project / "config" / "settings" / "base.py").read_text()
        assert base_py.count("'apps.catalog'") == 1


# ══════════════════════════════════════════════════════════════════════════════
# Tests d'intégration — generate_crud (API)
# ══════════════════════════════════════════════════════════════════════════════

class TestGenerateCrudApi:
    def test_appends_model_to_models_py(self, fake_app):
        model_data = {
            "model_name": "Article",
            "model_name_lower": "article",
            "fields": [
                {"name": "title", "type": "CharField", "attributes": {"max_length": "255"}},
                {"name": "content", "type": "TextField", "attributes": {}},
            ],
        }
        result = generate_crud(app_name="blog", model_data=model_data, is_api=True)
        assert result is True
        models_py = (fake_app / "apps" / "blog" / "models.py").read_text()
        assert "Article" in models_py
        assert "title" in models_py
        assert "content" in models_py

    def test_appends_serializer(self, fake_app):
        model_data = {"model_name": "Post", "model_name_lower": "post", "fields": []}
        generate_crud(app_name="blog", model_data=model_data, is_api=True)
        serializers_py = (fake_app / "apps" / "blog" / "serializers.py").read_text()
        assert "Post" in serializers_py

    def test_updates_urls_with_router(self, fake_app):
        model_data = {"model_name": "Comment", "model_name_lower": "comment", "fields": []}
        generate_crud(app_name="blog", model_data=model_data, is_api=True)
        urls_py = (fake_app / "apps" / "blog" / "urls.py").read_text()
        assert "CommentViewSet" in urls_py

    def test_fails_if_app_does_not_exist(self, fake_project):
        model_data = {"model_name": "Article", "model_name_lower": "article", "fields": []}
        result = generate_crud(app_name="nonexistent", model_data=model_data, is_api=True)
        assert result is False


# ══════════════════════════════════════════════════════════════════════════════
# Tests d'intégration — generate_crud (Web)
# ══════════════════════════════════════════════════════════════════════════════

class TestGenerateCrudWeb:
    @pytest.fixture()
    def web_app(self, fake_project):
        app_dir = fake_project / "apps" / "shop"
        app_dir.mkdir(parents=True)
        (app_dir / "__init__.py").touch()
        (app_dir / "migrations").mkdir()
        (app_dir / "migrations" / "__init__.py").touch()
        for f in ["models.py", "views.py", "forms.py"]:
            (app_dir / f).write_text("", encoding="utf-8")
        (app_dir / "urls.py").write_text(
            "from django.urls import path\nfrom . import views\napp_name = 'shop'\nurlpatterns = [\n]\n",
            encoding="utf-8",
        )
        return fake_project

    def test_appends_model_web(self, web_app):
        model_data = {
            "model_name": "Product",
            "model_name_lower": "product",
            "fields": [{"name": "name", "type": "CharField", "attributes": {"max_length": "200"}}],
        }
        result = generate_crud(app_name="shop", model_data=model_data, is_api=False)
        assert result is True
        models_py = (web_app / "apps" / "shop" / "models.py").read_text()
        assert "Product" in models_py

    def test_appends_form_web(self, web_app):
        model_data = {"model_name": "Product", "model_name_lower": "product", "fields": []}
        generate_crud(app_name="shop", model_data=model_data, is_api=False)
        forms_py = (web_app / "apps" / "shop" / "forms.py").read_text()
        assert "Product" in forms_py
