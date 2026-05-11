import os
from pathlib import Path
from rich.console import Console
from .app_generator import generate_app

console = Console()

def setup_auth(is_api: bool):
    """Génère le module d'authentification complet (Custom User, JWT ou Web)."""
    cwd = Path.cwd()
    app_name = "accounts"
    app_dir = cwd / "apps" / app_name
    
    if app_dir.exists():
        console.print("[yellow]L'application 'accounts' existe déjà. Annulation.[/yellow]")
        return False
        
    console.print(f"[yellow]⏳ Création de l'application '{app_name}'...[/yellow]")
    
    # 1. On utilise notre propre fonction pour créer la structure de base
    generate_app(app_name=app_name, is_api=is_api)
    
    # 2. On écrase le models.py avec un Custom User
    models_content = """from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    # Ajoute tes champs personnalisés ici (ex: phone_number, avatar, bio)
    pass
"""
    with open(app_dir / "models.py", "w", encoding="utf-8") as f:
        f.write(models_content)
        
    # 3. On configure l'Admin pour ce Custom User
    admin_content = """from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    pass
"""
    with open(app_dir / "admin.py", "w", encoding="utf-8") as f:
        f.write(admin_content)

    # 4. Configuration spécifique API vs WEB
    if is_api:
        # URLs pour JWT
        urls_content = """from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

app_name = 'accounts'

urlpatterns = [
    path('login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
"""
        with open(app_dir / "urls.py", "w", encoding="utf-8") as f:
            f.write(urls_content)
            
    else:
        # ---> NOUVEAU : Création d'un formulaire personnalisé pour l'inscription <---
        forms_content = """from django.contrib.auth.forms import UserCreationForm
from .models import User

class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email',)
"""
        with open(app_dir / "forms.py", "w", encoding="utf-8") as f:
            f.write(forms_content)

        # Vues Web mises à jour pour utiliser notre formulaire
        views_content = """from django.urls import reverse_lazy
from django.views.generic import CreateView
from .models import User
from .forms import CustomUserCreationForm

class RegisterView(CreateView):
    model = User
    form_class = CustomUserCreationForm
    template_name = 'accounts/register.html'
    success_url = reverse_lazy('accounts:login')
"""
        with open(app_dir / "views.py", "w", encoding="utf-8") as f:
            f.write(views_content)
            
        urls_content = """from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='accounts/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),
    path('register/', views.RegisterView.as_view(), name='register'),
]
"""
        with open(app_dir / "urls.py", "w", encoding="utf-8") as f:
            f.write(urls_content)

        # Création des templates HTML stylisés avec notre injection JS de Tailwind
        html_dir = app_dir / "templates" / "accounts"
        html_dir.mkdir(parents=True, exist_ok=True)
        
        login_html = """{% extends 'base.html' %}
{% block content %}
<div class="max-w-md mx-auto mt-10">
    <h2 class="text-3xl font-bold mb-6">Connexion</h2>
    <form method="post" class="space-y-4 django-fields">
        {% csrf_token %}
        {{ form.as_p }}
        <button type="submit" class="w-full bg-blue-600 text-white py-2 rounded-md hover:bg-blue-700 transition">Se connecter</button>
    </form>
    <p class="mt-4 text-sm text-gray-600">Pas encore de compte ? <a href="{% url 'accounts:register' %}" class="text-blue-600 hover:underline">S'inscrire</a></p>
</div>
<script>
    document.addEventListener("DOMContentLoaded", function() {
        const formDiv = document.querySelector('.django-fields');
        formDiv.querySelectorAll('p').forEach(p => p.classList.add('flex', 'flex-col', 'gap-1', 'mb-4'));
        formDiv.querySelectorAll('label').forEach(label => label.classList.add('text-sm', 'font-semibold', 'text-gray-700'));
        formDiv.querySelectorAll('input').forEach(input => input.classList.add('w-full', 'px-4', 'py-2', 'border', 'border-gray-300', 'rounded-md', 'focus:ring-2', 'focus:ring-blue-500'));
    });
</script>
{% endblock %}"""
        with open(html_dir / "login.html", "w", encoding="utf-8") as f:
            f.write(login_html)

        register_html = """{% extends 'base.html' %}
{% block content %}
<div class="max-w-md mx-auto mt-10">
    <h2 class="text-3xl font-bold mb-6">Inscription</h2>
    <form method="post" class="space-y-4 django-fields">
        {% csrf_token %}
        {{ form.as_p }}
        <button type="submit" class="w-full bg-green-600 text-white py-2 rounded-md hover:bg-green-700 transition">S'inscrire</button>
    </form>
    <p class="mt-4 text-sm text-gray-600">Déjà un compte ? <a href="{% url 'accounts:login' %}" class="text-blue-600 hover:underline">Se connecter</a></p>
</div>
<script>
    document.addEventListener("DOMContentLoaded", function() {
        const formDiv = document.querySelector('.django-fields');
        formDiv.querySelectorAll('p').forEach(p => p.classList.add('flex', 'flex-col', 'gap-1', 'mb-4', 'text-gray-500', 'text-xs'));
        formDiv.querySelectorAll('label').forEach(label => label.classList.add('text-sm', 'font-semibold', 'text-gray-700'));
        formDiv.querySelectorAll('input').forEach(input => input.classList.add('w-full', 'px-4', 'py-2', 'border', 'border-gray-300', 'rounded-md', 'focus:ring-2', 'focus:ring-blue-500', 'text-base'));
    });
</script>
{% endblock %}"""
        with open(html_dir / "register.html", "w", encoding="utf-8") as f:
            f.write(register_html)

    # 5. Mise à jour du base.py pour enregistrer le Custom User et (si API) JWT
    base_py_path = list(cwd.glob("*/settings/base.py"))[0]
    with open(base_py_path, "a", encoding="utf-8") as f:
        f.write("\n# === CONFIGURATION AUTHENTIFICATION (Générée par dj-maker) ===\n")
        f.write("AUTH_USER_MODEL = 'accounts.User'\n")
        f.write("LOGIN_REDIRECT_URL = '/'\n")
        f.write("LOGOUT_REDIRECT_URL = '/accounts/login/'\n")
        
        if is_api:
            f.write("""
# Configuration REST Framework et SimpleJWT
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    )
}
""")

    console.print(f"\n[bold green]✅ Module d'authentification ('accounts') configuré avec succès ![/bold green]")
    return True