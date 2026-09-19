"""
Tests fonctionnels de la CLI dj-maker.
Couvre les 4 commandes via typer.testing.CliRunner (sans interaction utilisateur).
"""

import json
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest
from typer.testing import CliRunner

from maker.cli import app, get_project_config, save_project_config

runner = CliRunner()


# ══════════════════════════════════════════════════════════════════════════════
# Fixtures
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture()
def tmp_project(tmp_path):
    """
    Crée un faux projet dj-maker minimal dans un répertoire temporaire.
    Simule un projet généré par `dj-maker new`.
    """
    (tmp_path / "apps").mkdir()
    (tmp_path / "config" / "settings").mkdir(parents=True)
    (tmp_path / "config" / "settings" / "base.py").write_text(
        "LOCAL_APPS = [\n]\n", encoding="utf-8"
    )
    (tmp_path / "config" / "urls.py").write_text(
        "from django.urls import path, include\nurlpatterns = [\n]\n", encoding="utf-8"
    )
    (tmp_path / "manage.py").write_text("# manage.py\n", encoding="utf-8")
    config = {"is_api": True}
    (tmp_path / ".djmaker.json").write_text(json.dumps(config), encoding="utf-8")
    return tmp_path


# ══════════════════════════════════════════════════════════════════════════════
# Tests unitaires — utilitaires CLI
# ══════════════════════════════════════════════════════════════════════════════

class TestGetProjectConfig:
    def test_returns_default_when_no_config_file(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        config = get_project_config()
        assert config == {"is_api": True}

    def test_reads_existing_config(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        (tmp_path / ".djmaker.json").write_text('{"is_api": false}', encoding="utf-8")
        config = get_project_config()
        assert config["is_api"] is False

    def test_handles_corrupted_config(self, tmp_path, monkeypatch, capsys):
        monkeypatch.chdir(tmp_path)
        (tmp_path / ".djmaker.json").write_text("INVALID JSON{{", encoding="utf-8")
        config = get_project_config()
        assert config == {"is_api": True}


class TestSaveProjectConfig:
    def test_saves_config_to_file(self, tmp_path):
        save_project_config({"is_api": True}, target_dir=str(tmp_path))
        config_file = tmp_path / ".djmaker.json"
        assert config_file.exists()
        data = json.loads(config_file.read_text())
        assert data["is_api"] is True

    def test_saves_web_config(self, tmp_path):
        save_project_config({"is_api": False}, target_dir=str(tmp_path))
        data = json.loads((tmp_path / ".djmaker.json").read_text())
        assert data["is_api"] is False


# ══════════════════════════════════════════════════════════════════════════════
# Tests fonctionnels — Commande `new`
# ══════════════════════════════════════════════════════════════════════════════

class TestCommandNew:
    @patch("maker.cli.generate_project")
    @patch("maker.cli.questionary")
    def test_new_api_project_success(self, mock_q, mock_gen, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        mock_q.text.return_value.ask.return_value = "myproject"
        mock_q.select.return_value.ask.return_value = "API (Django REST Framework)"
        mock_gen.return_value = True

        result = runner.invoke(app, ["new"])

        assert result.exit_code == 0
        mock_gen.assert_called_once_with(project_name="myproject", project_type="api")

    @patch("maker.cli.generate_project")
    @patch("maker.cli.questionary")
    def test_new_web_project_success(self, mock_q, mock_gen, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        mock_q.text.return_value.ask.return_value = "mywebapp"
        mock_q.select.return_value.ask.return_value = "Web App (Templates HTML)"
        mock_gen.return_value = True

        result = runner.invoke(app, ["new"])

        assert result.exit_code == 0
        mock_gen.assert_called_once_with(project_name="mywebapp", project_type="web")

    @patch("maker.cli.generate_project")
    @patch("maker.cli.questionary")
    def test_new_exits_on_generator_failure(self, mock_q, mock_gen, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        mock_q.text.return_value.ask.return_value = "myproject"
        mock_q.select.return_value.ask.return_value = "API (Django REST Framework)"
        mock_gen.return_value = False

        result = runner.invoke(app, ["new"])

        assert result.exit_code == 1

    @patch("maker.cli.questionary")
    def test_new_exits_on_user_cancel(self, mock_q, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        mock_q.text.return_value.ask.return_value = None  # annulation utilisateur

        result = runner.invoke(app, ["new"])

        assert result.exit_code == 1


# ══════════════════════════════════════════════════════════════════════════════
# Tests fonctionnels — Commande `add-app`
# ══════════════════════════════════════════════════════════════════════════════

class TestCommandAddApp:
    @patch("maker.cli.generate_app")
    def test_add_app_with_argument(self, mock_gen, tmp_project, monkeypatch):
        monkeypatch.chdir(tmp_project)
        mock_gen.return_value = True

        result = runner.invoke(app, ["add-app", "products"])

        assert result.exit_code == 0
        mock_gen.assert_called_once_with(app_name="products", is_api=True)

    @patch("maker.cli.generate_app")
    @patch("maker.cli.questionary")
    def test_add_app_interactive(self, mock_q, mock_gen, tmp_project, monkeypatch):
        monkeypatch.chdir(tmp_project)
        mock_q.text.return_value.ask.return_value = "orders"
        mock_gen.return_value = True

        result = runner.invoke(app, ["add-app"])

        assert result.exit_code == 0
        mock_gen.assert_called_once_with(app_name="orders", is_api=True)

    @patch("maker.cli.generate_app")
    def test_add_app_web_mode(self, mock_gen, tmp_project, monkeypatch):
        monkeypatch.chdir(tmp_project)
        (tmp_project / ".djmaker.json").write_text('{"is_api": false}', encoding="utf-8")
        mock_gen.return_value = True

        result = runner.invoke(app, ["add-app", "blog"])

        assert result.exit_code == 0
        mock_gen.assert_called_once_with(app_name="blog", is_api=False)


# ══════════════════════════════════════════════════════════════════════════════
# Tests fonctionnels — Commande `add-model`
# ══════════════════════════════════════════════════════════════════════════════

class TestCommandAddModel:
    @patch("maker.cli.generate_crud")
    @patch("maker.cli.ask_model_details")
    def test_add_model_with_app_argument(self, mock_ask, mock_gen, tmp_project, monkeypatch):
        monkeypatch.chdir(tmp_project)
        mock_ask.return_value = {
            "model_name": "Article",
            "model_name_lower": "article",
            "fields": [],
        }
        mock_gen.return_value = True

        result = runner.invoke(app, ["add-model", "blog"])

        assert result.exit_code == 0
        mock_gen.assert_called_once()
        call_kwargs = mock_gen.call_args
        assert call_kwargs[1]["app_name"] == "blog" or call_kwargs[0][0] == "blog"

    @patch("maker.cli.generate_crud")
    @patch("maker.cli.ask_model_details")
    @patch("maker.cli.questionary")
    def test_add_model_asks_app_name_when_missing(self, mock_q, mock_ask, mock_gen, tmp_project, monkeypatch):
        monkeypatch.chdir(tmp_project)
        mock_q.text.return_value.ask.return_value = "products"
        mock_ask.return_value = {"model_name": "Product", "model_name_lower": "product", "fields": []}
        mock_gen.return_value = True

        result = runner.invoke(app, ["add-model"])

        assert result.exit_code == 0


# ══════════════════════════════════════════════════════════════════════════════
# Tests fonctionnels — Commande `add-auth`
# ══════════════════════════════════════════════════════════════════════════════

class TestCommandAddAuth:
    @patch("maker.cli.setup_auth")
    def test_add_auth_api(self, mock_auth, tmp_project, monkeypatch):
        monkeypatch.chdir(tmp_project)
        mock_auth.return_value = True

        result = runner.invoke(app, ["add-auth"])

        assert result.exit_code == 0
        mock_auth.assert_called_once_with(is_api=True)

    @patch("maker.cli.setup_auth")
    def test_add_auth_web(self, mock_auth, tmp_project, monkeypatch):
        monkeypatch.chdir(tmp_project)
        (tmp_project / ".djmaker.json").write_text('{"is_api": false}', encoding="utf-8")
        mock_auth.return_value = True

        result = runner.invoke(app, ["add-auth"])

        assert result.exit_code == 0
        mock_auth.assert_called_once_with(is_api=False)
