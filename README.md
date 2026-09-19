# 🚀 dj-maker

**dj-maker** est un outil CLI (Command Line Interface) ultra-puissant conçu pour accélérer et standardiser la création de projets Django. Fini le boilerplate répétitif : générez des projets, des applications, des modèles et des systèmes d'authentification complets avec les meilleures pratiques de l'industrie en quelques secondes.

Que vous construisiez une **API REST** (avec Django REST Framework, JWT, Swagger) ou une **Application Web** (avec templates et TailwindCSS), `dj-maker` s'adapte à vos besoins.

---

## ✨ Fonctionnalités clés

- 🏗 **Architecture modulaire** : Configuration découpée (`base.py`, `dev.py`, `prod.py`), gestion des variables d'environnement (`.env`) préconfigurée.
- ⚙️ **Deux modes de génération** : `--api` (DRF, Swagger) ou `--web` (Templates, TailwindCSS).
- 🔐 **Authentification clé en main** : Génération d'un `Custom User`, endpoints JWT pour API ou vues/templates stylisés pour Web.
- 🛡 **Sécurité de la base de données** : Introspection intelligente, sauvegarde automatique de SQLite et réinitialisation sécurisée des migrations en cas de conflit `AUTH_USER_MODEL`.
- 📦 **Génération CRUD automatique** : Créez vos apps et modèles avec leurs Serializers, Views, Urls et Admin en une seule commande.

---

## 📦 Installation

*(Si le paquet est publié sur PyPI)*
```bash
pip install dj-maker
```

*(Si vous l'utilisez en local)*
```bash
git clone https://github.com/votre-user/dj-maker.git
cd dj-maker
pip install -e .
```

---

## 🛠 Guide d'utilisation

### 1. Initialiser un nouveau projet

Créez un nouveau projet Django avec une structure de dossiers propre.

**Pour une API REST (recommandé) :**
```bash
dj-maker new mon_projet --api
```
*Inclus : Django REST Framework, drf-spectacular (Swagger/Redoc), pagination, permissions par défaut.*

**Pour une application Web classique :**
```bash
dj-maker new mon_projet --web
```
*Inclus : Configuration des templates, fichiers statiques.*

### 2. Ajouter l'authentification (Custom User)

Génère une application `accounts` complète basée sur un `AbstractUser` personnalisé.

```bash
cd mon_projet
dj-maker add-auth #python maker/cli.py add-auth
```

**Ce que fait cette commande :**
- Crée le modèle `accounts.User`.
- Configure `AUTH_USER_MODEL` dans `settings/base.py`.
- **Mode API** : Installe SimpleJWT, configure un token à 3 minutes (7 jours pour le refresh), et génère les routes de login/register/refresh visibles dans Swagger.
- **Mode Web** : Génère les formulaires d'inscription et les pages de connexion/inscription stylisées avec Tailwind CSS.
- **Auto-Reset DB** : Si vous lancez cette commande après avoir déjà migré la base, `dj-maker` sauvegarde intelligemment votre `db.sqlite3` dans un dossier `backups/`, réinitialise les fichiers de migrations, et recrée tout dans le bon ordre pour éviter l'erreur redoutée de dépendance `admin.0001_initial`.

> **💡 Bonne pratique :** Lancez toujours `dj-maker add-auth` **immédiatement après** la création du projet, avant de créer d'autres applications ou d'ajouter des données.

### 3. Créer une nouvelle application

Ajoute une nouvelle application structurée dans le dossier `apps/`.

```bash
dj-maker add-app nom_de_l_app  #python maker/cli.py init-project
```
*L'application est automatiquement ajoutée à `LOCAL_APPS` dans vos settings.*

### 4. Générer des Modèles (CRUD)

Générez rapidement vos modèles avec tout le boilerplate associé (Admin, Serializers/Forms, Views, URLs).

```bash
dj-maker add-model nom_de_l_app NomDuModele [champs...]
```
*(Adaptez cette section selon la syntaxe exacte de votre commande add-model).*

---

## 🗃️ Structure générée

Voici un aperçu de l'architecture d'un projet généré par `dj-maker` :

```text
mon_projet/
├── apps/                   # Toutes vos applications vivent ici
│   ├── accounts/           # Généré via `add-auth`
│   └── produit/            # Généré via `add-app produit`
├── config/
│   ├── settings/
│   │   ├── base.py         # Config commune
│   │   ├── dev.py          # Config locale (DEBUG=True)
│   │   └── prod.py         # Config production
│   ├── urls.py
│   └── wsgi.py / asgi.py
├── backups/                # Sauvegardes SQLite automatiques
├── .env                    # Variables d'environnement
├── manage.py
└── requirements.txt
```

---

## 📚 API Endpoints générés (Mode API)

Si vous utilisez `--api` et `add-auth`, votre projet inclut directement :

| Méthode | Endpoint | Description |
|---|---|---|
| `GET` | `/api/schema/` | Schéma OpenAPI (généré par drf-spectacular) |
| `GET` | `/api/docs/` | Interface Swagger UI |
| `POST` | `/api/accounts/register/` | Inscription d'un nouvel utilisateur |
| `POST` | `/api/accounts/login/` | Obtention des tokens JWT (Access & Refresh) |
| `POST` | `/api/accounts/refresh/` | Rafraîchissement de l'Access Token |

---

## ⚠️ Avertissement sur les Bases de Données Externes

Si vous utilisez `PostgreSQL` ou `MySQL` et que vous lancez `add-auth` **après** avoir déjà migré des données, `dj-maker` détectera les données et se mettra en pause par sécurité. Il vous demandera de vider manuellement votre schéma (ex: `DROP SCHEMA public CASCADE; CREATE SCHEMA public;`) avant de poursuivre, car l'outil ne supprime jamais une base de données de production automatiquement.

---

## 🤝 Contribution

Les contributions sont les bienvenues ! Pour contribuer :
1. Forkez le projet
2. Créez une branche (`git checkout -b feature/ma-feature`)
3. Commitez vos changements (`git commit -m 'Ajout d'une feature'`)
4. Poussez la branche (`git push origin feature/ma-feature`)
5. Ouvrez une Pull Request

## 📄 Licence

Distribué sous la licence MIT.