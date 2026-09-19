import os
import sys
import shutil
import subprocess
import re
from pathlib import Path
from datetime import datetime
from rich.console import Console


console = Console()


# ============================================================
# DÉPENDANCES
# ============================================================

def _pip_install(package: str, display_name: str = None):
    name = display_name or package
    console.print(f"[dim]  → Installation de {name}...[/dim]")
    
    cwd = Path.cwd()
    
    # 1. Détection robuste de l'exécutable Python du projet cible
    # Même si l'utilisateur a un autre venv parent activé, on force l'utilisation du venv local
    venv_python = cwd / "venv" / "Scripts" / "python.exe"  # Windows
    if not venv_python.exists():
        venv_python = cwd / "venv" / "bin" / "python"      # Mac/Linux
        
    if not venv_python.exists():
        # Fallback de dernier recours si pas de dossier 'venv' trouvé
        venv_python = Path(sys.executable)

    # 2. Installation explicite
    try:
        subprocess.run(
            [str(venv_python), "-m", "pip", "install", package, "-q"],
            check=True,
            capture_output=True,
            text=True
        )
        console.print(f"[dim]  ✓ {name} installé dans le venv local.[/dim]")
    except subprocess.CalledProcessError as e:
        console.print(f"[red]❌ Erreur lors de l'installation de {name}.[/red]")
        console.print(f"[dim]{e.stderr}[/dim]")
        return  # Si ça échoue, on ne l'ajoute pas aux requirements

    # 3. Ajout dans requirements/base.txt
    req_file = cwd / "requirements" / "base.txt"
    if req_file.exists():
        content = req_file.read_text(encoding="utf-8")
        
        # Extrait le vrai nom du package (ex: 'drf-spectacular' depuis 'drf-spectacular[sidecar]')
        base_pkg_name = package.split('[')[0].split('==')[0]
        
        if base_pkg_name not in content:
            with open(req_file, "a", encoding="utf-8") as f:
                f.write(f"{package}\n")
            console.print(f"[dim]  ✓ Ajouté à requirements/base.txt[/dim]")


def _ensure_api_dependencies():
    # Installe toujours les dépendances pour s'assurer qu'elles sont dans le venv
    _pip_install("djangorestframework-simplejwt")
    _pip_install("drf-spectacular[sidecar]")


# ============================================================
# BASE DE DONNÉES — INTROSPECTION AGNOCISTIQUE
# ============================================================

def _get_db_info(cwd: Path):
    """Détecte le moteur et s'il y a des données."""
    script = """
import sys
import django
from django.conf import settings
from django.db import connection

django.setup()
try:
    engine = settings.DATABASES['default']['ENGINE'].split('.')[-1]
except Exception:
    engine = 'unknown'

has_data = False
try:
    tables = connection.introspection.table_names()
    user_tables = [t for t in tables if not t.startswith(('django_', 'auth_', 'sqlite_'))]
    with connection.cursor() as cursor:
        for t in user_tables:
            cursor.execute(f'SELECT COUNT(*) FROM {connection.ops.quote_name(t)}')
            if cursor.fetchone()[0] > 0:
                has_data = True
                break
except Exception:
    pass

print(f"{engine},{has_data}")
"""
    res = subprocess.run(
        [sys.executable, "manage.py", "shell", "-c", script],
        cwd=cwd, capture_output=True, text=True
    )
    try:
        engine, has_data_str = res.stdout.strip().split(',')
        return engine, has_data_str == 'True'
    except Exception:
        return "unknown", False


def _backup_sqlite(cwd: Path) -> Path | None:
    db = cwd / "db.sqlite3"
    if not db.exists():
        return None

    backup_dir = cwd / "backups"
    backup_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"db_backup_{timestamp}.sqlite3"
    shutil.copy2(db, backup_path)
    console.print(f"[green]  ✓ Sauvegarde créée : backups/db_backup_{timestamp}.sqlite3[/green]")
    return backup_path


def _clean_migrations(cwd: Path):
    count = 0
    for migration_file in cwd.rglob("migrations/0*.py"):
        migration_file.unlink()
        count += 1
    if count > 0:
        console.print(f"[dim]  ✓ {count} fichier(s) de migration supprimés.[/dim]")


def _reset_database(cwd: Path) -> bool:
    engine, has_data = _get_db_info(cwd)

    if has_data:
        console.print(f"\n[bold red]⚠️  ATTENTION : Des données existent dans la base ({engine}) ![/bold red]")
        console.print("[yellow]   Changer AUTH_USER_MODEL nécessite de vider complètement la base.[/yellow]")

        if engine == "sqlite3":
            console.print("[yellow]   Une sauvegarde de db.sqlite3 sera créée avant suppression.[/yellow]")
            
        confirm = input("\n   Continuer ? (oui/non) : ").strip().lower()
        if confirm not in ("oui", "o", "yes", "y"):
            console.print("\n[red]   ❌ Opération annulée. Aucune modification effectuée.[/red]")
            return False

    _clean_migrations(cwd)

    if engine == "sqlite3":
        db = cwd / "db.sqlite3"
        if db.exists():
            _backup_sqlite(cwd)
            db.unlink()
            console.print("[dim]  ✓ db.sqlite3 supprimée.[/dim]")
            
    elif engine in ("postgresql", "postgresql_psycopg2", "mysql"):
        console.print(f"\n[bold yellow]⚠️  Base de données externe détectée ({engine}).[/bold yellow]")
        console.print("[yellow]   dj-maker ne peut pas la supprimer automatiquement par sécurité.[/yellow]")
        console.print("[yellow]   👉 Tu dois VIDER LA BASE manuellement maintenant.[/yellow]")
        console.print("[dim]   (Ex. Postgres : DROP SCHEMA public CASCADE; CREATE SCHEMA public;)[/dim]")
        input("\n   Appuie sur Entrée quand tu as vidé la base pour continuer...")

    return True


# ============================================================
# MIGRATIONS
# ============================================================

def _get_python(cwd: Path) -> str:
    """Retourne le Python du venv local si disponible, sinon le Python courant."""
    candidates = [
        cwd / "venv" / "Scripts" / "python.exe",  # Windows
        cwd / "venv" / "bin" / "python",           # Linux/Mac
        cwd / ".venv" / "Scripts" / "python.exe",
        cwd / ".venv" / "bin" / "python",
    ]
    for p in candidates:
        if p.exists():
            return str(p)
    return sys.executable


def _run_migrations(cwd: Path):
    manage_py = cwd / "manage.py"
    if not manage_py.exists():
        console.print("[red]❌ manage.py introuvable — migrations non lancées.[/red]")
        return

    python = _get_python(cwd)
    console.print("[dim]  → makemigrations accounts (prioritaire)...[/dim]")
    subprocess.run([python, "manage.py", "makemigrations", "accounts"], cwd=cwd, check=True)
    console.print("[dim]  → makemigrations (toutes les apps)...[/dim]")
    subprocess.run([python, "manage.py", "makemigrations"], cwd=cwd, check=True)
    console.print("[dim]  → migrate...[/dim]")
    subprocess.run([python, "manage.py", "migrate"], cwd=cwd, check=True)
    console.print("[green]  ✓ Base de données recréée proprement.[/green]")


# ============================================================
# MISE À JOUR DE base.py
# ============================================================

def _update_base_py(base_py_path: Path, is_api: bool):
    with open(base_py_path, "r", encoding="utf-8") as f:
        content = f.read()

    if is_api and "'rest_framework_simplejwt'" not in content:
        content = content.replace(
            "'drf_spectacular',",
            "'drf_spectacular',\n    'rest_framework_simplejwt',"
        )

    if is_api and "DEFAULT_AUTHENTICATION_CLASSES" not in content:
        auth_config = """
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],"""
        if "REST_FRAMEWORK = {" in content:
            content = content.replace("REST_FRAMEWORK = {", f"REST_FRAMEWORK = {{{auth_config}")
        else:
            content += f"\nREST_FRAMEWORK = {{{auth_config}\n}}\n"

    # Injection durée du token JWT (3 minutes)
    if is_api and "SIMPLE_JWT" not in content:
        content += "\n# === CONFIGURATION SIMPLE JWT ===\n"
        content += "from datetime import timedelta\n"
        content += "SIMPLE_JWT = {\n"
        content += "    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=3),\n"
        content += "    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),\n"
        content += "}\n"

    if "AUTH_USER_MODEL" not in content:
        content += "\n# === AUTHENTIFICATION (généré par dj-maker) ===\n"
        content += "AUTH_USER_MODEL = 'accounts.User'\n"
        content += "LOGIN_REDIRECT_URL = '/'\n"
        content += "LOGOUT_REDIRECT_URL = '/accounts/login/'\n"

    with open(base_py_path, "w", encoding="utf-8") as f:
        f.write(content)


# ============================================================
# AUTH API (Serializers, Views JWT + Register, Urls)
# ============================================================

def _generate_api_auth(app_dir: Path):
    """Génère urls.py, views.py et serializers.py pour l'API."""
    
    (app_dir / "serializers.py").write_text('''\
from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import User


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'password_confirm')

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({"password_confirm": "Les mots de passe ne correspondent pas."})
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password']
        )
        return user
''', encoding="utf-8")

    (app_dir / "views.py").write_text('''\
from rest_framework import generics
from rest_framework.permissions import AllowAny
from .models import User
from .serializers import RegisterSerializer
from drf_spectacular.utils import extend_schema


class RegisterAPIView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = (AllowAny,)
    serializer_class = RegisterSerializer

    @extend_schema(
        tags=["Authentification"],
        summary="Inscription — Créer un compte",
        description="Crée un nouvel utilisateur. Les mots de passe doivent correspondre."
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)
''', encoding="utf-8")

    (app_dir / "urls.py").write_text('''\
from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from drf_spectacular.utils import extend_schema
from .views import RegisterAPIView

app_name = "accounts"

urlpatterns = [
    path(
        "login/",
        extend_schema(
            tags=["Authentification"],
            summary="Connexion — Obtenir les tokens JWT",
            description="Retourne un access token (3 min) et un refresh token (7 jours).",
        )(TokenObtainPairView).as_view(),
        name="token_obtain_pair",
    ),
    path(
        "refresh/",
        extend_schema(
            tags=["Authentification"],
            summary="Rafraîchir le token",
            description="Utilise le refresh token pour obtenir un nouvel access token.",
        )(TokenRefreshView).as_view(),
        name="token_refresh",
    ),
    path(
        "register/",
        RegisterAPIView.as_view(),
        name="register",
    ),
]
''', encoding="utf-8")


# ============================================================
# AUTH WEB (login / logout / register + templates Tailwind)
# ============================================================

def _generate_web_auth(app_dir: Path):
    (app_dir / "forms.py").write_text('''\
from django.contrib.auth.forms import UserCreationForm
from .models import User

class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ("email",)
''', encoding="utf-8")

    (app_dir / "views.py").write_text('''\
from django.urls import reverse_lazy
from django.views.generic import CreateView
from .models import User
from .forms import CustomUserCreationForm

class RegisterView(CreateView):
    model = User
    form_class = CustomUserCreationForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("accounts:login")
''', encoding="utf-8")

    (app_dir / "urls.py").write_text('''\
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", auth_views.LoginView.as_view(template_name="accounts/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(next_page="/"), name="logout"),
    path("register/", views.RegisterView.as_view(), name="register"),
]
''', encoding="utf-8")

    html_dir = app_dir / "templates" / "accounts"
    html_dir.mkdir(parents=True, exist_ok=True)

    _JS_STYLE = """\
<script>
document.addEventListener("DOMContentLoaded", function () {
  const f = document.querySelector(".django-fields");
  if (!f) return;
  f.querySelectorAll("p").forEach((p) => p.classList.add("flex", "flex-col", "gap-1", "mb-4"));
  f.querySelectorAll("label").forEach((l) => l.classList.add("text-sm", "font-semibold", "text-gray-700"));
  f.querySelectorAll("input").forEach((i) => i.classList.add("w-full", "px-4", "py-2", "border", "border-gray-300", "rounded-md", "focus:ring-2", "focus:ring-blue-500", "text-base"));
});
</script>"""

    (html_dir / "login.html").write_text(f"""\
{{% extends 'base.html' %}}
{{% block content %}}
<div class="max-w-md mx-auto mt-10">
  <h2 class="text-3xl font-bold mb-6">Connexion</h2>
  <form method="post" class="space-y-4 django-fields">
    {{% csrf_token %}}
    {{{{ form.as_p }}}}
    <button type="submit" class="w-full bg-blue-600 text-white py-2 rounded-md hover:bg-blue-700 transition">Se connecter</button>
  </form>
  <p class="mt-4 text-sm text-gray-600">Pas encore de compte ? <a href="{{% url 'accounts:register' %}}" class="text-blue-600 hover:underline">S'inscrire</a></p>
</div>
{_JS_STYLE}
{{% endblock %}}
""", encoding="utf-8")

    (html_dir / "register.html").write_text(f"""\
{{% extends 'base.html' %}}
{{% block content %}}
<div class="max-w-md mx-auto mt-10">
  <h2 class="text-3xl font-bold mb-6">Inscription</h2>
  <form method="post" class="space-y-4 django-fields">
    {{% csrf_token %}}
    {{{{ form.as_p }}}}
    <button type="submit" class="w-full bg-green-600 text-white py-2 rounded-md hover:bg-green-700 transition">S'inscrire</button>
  </form>
  <p class="mt-4 text-sm text-gray-600">Déjà un compte ? <a href="{{% url 'accounts:login' %}}" class="text-blue-600 hover:underline">Se connecter</a></p>
</div>
{_JS_STYLE}
{{% endblock %}}
""", encoding="utf-8")


# ============================================================
# CORRECTIF : config/views.py manquant (mode Web)
# ============================================================

def _ensure_config_views(cwd: Path):
    """Cree config/views.py s il est absent (projets crees avant le correctif v0.2)."""
    config_dir = cwd / "config"
    views_file = config_dir / "views.py"
    if views_file.exists():
        return  # deja present, rien a faire

    # Recupere le nom du projet depuis settings/base.py ou le dossier courant
    project_name = cwd.name

    views_file.write_text('''\
from django.shortcuts import render
from django.conf import settings


def home_view(request):
    """Vue de la page d accueil : liste les applications locales installes."""
    IGNORED_APPS = ["accounts", "core", "common"]
    local_apps = []
    if hasattr(settings, "LOCAL_APPS"):
        for app in settings.LOCAL_APPS:
            app_name = app.split(".")[-1]
            if app_name.lower() in IGNORED_APPS:
                continue
            local_apps.append({
                "name": app_name.capitalize(),
                "url_namespace": f"{app_name}:{app_name}-list",
            })
    context = {
        "project_name": settings.BASE_DIR.name,
        "apps": local_apps,
    }
    return render(request, "home.html", context)
''', encoding="utf-8")
    console.print("[dim]   config/views.py cree (manquant).[/dim]")


# ============================================================
# POINT D'ENTRÉE PRINCIPAL
# ============================================================

def setup_auth(is_api: bool):
    cwd = Path.cwd()
    app_name = "accounts"
    app_dir = cwd / "apps" / app_name

    if app_dir.exists():
        console.print("[yellow]⚠️  L'application 'accounts' existe déjà. Annulation.[/yellow]")
        return False

    console.print(f"\n[bold cyan]🔐 Génération du module d'authentification...[/bold cyan]\n")

    if is_api:
        console.print("[dim]📦 Vérification des dépendances...[/dim]")
        _ensure_api_dependencies()

    console.print("[dim]📁 Création de la structure...[/dim]")
    from .app_generator import generate_app
    generate_app(app_name=app_name, is_api=is_api)

    (app_dir / "models.py").write_text('''\
from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    """
    Utilisateur personnalisé.
    Ajoute tes champs ici : phone_number, avatar, bio, etc.
    """
    pass
''', encoding="utf-8")

    (app_dir / "admin.py").write_text('''\
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    pass
''', encoding="utf-8")

    if is_api:
        _generate_api_auth(app_dir)
    else:
        _generate_web_auth(app_dir)
        # S'assurer que config/views.py existe (absent sur projets generes avant le correctif)
        _ensure_config_views(cwd)

    console.print("[dim]⚙️  Mise à jour de la configuration...[/dim]")
    base_py_candidates = list(cwd.glob("*/settings/base.py"))
    if not base_py_candidates:
        console.print("[red]❌ Impossible de trouver settings/base.py.[/red]")
        return False
    _update_base_py(base_py_candidates[0], is_api)

    console.print("[dim]🗃️  Vérification de la base de données...[/dim]")
    ok = _reset_database(cwd)
    if not ok:
        return False

    _run_migrations(cwd)

    console.print(f"\n[bold green]✅ Authentification configurée ![/bold green]")
    console.print("[dim]   Modèle : accounts.User[/dim]")
    if is_api:
        console.print("[dim]   POST /api/accounts/register/ → Inscription d'un utilisateur[/dim]")
        console.print("[dim]   POST /api/accounts/login/    → Obtenir tokens JWT (valides 3min)[/dim]")
        console.print("[dim]   POST /api/accounts/refresh/  → Rafraîchir le token[/dim]")
    else:
        console.print("[dim]   /accounts/login/    → Connexion[/dim]")
        console.print("[dim]   /accounts/logout/   → Déconnexion[/dim]")
        console.print("[dim]   /accounts/register/ → Inscription[/dim]")

    return True