"""
Constantes globales de dj-maker.
Centralise toutes les valeurs magiques du projet.
"""

VERSION = "0.1.0"

# ── Types de projet ─────────────────────────────────────────────────────────
PROJECT_TYPE_API = "api"
PROJECT_TYPE_WEB = "web"
PROJECT_TYPES = (PROJECT_TYPE_API, PROJECT_TYPE_WEB)

# ── Fichiers générés par app ─────────────────────────────────────────────────
API_APP_FILES = [
    "admin.py", "models.py", "views.py",
    "serializers.py", "permissions.py",
    "tests.py", "services.py",
]
WEB_APP_FILES = [
    "admin.py", "models.py", "views.py",
    "forms.py", "tests.py",
]

# ── Types de champs Django disponibles ──────────────────────────────────────
FIELD_TYPES = [
    "CharField",
    "TextField",
    "IntegerField",
    "DecimalField",
    "BooleanField",
    "DateTimeField",
    "ForeignKey",
]

FIELD_DEFAULT_ATTRS = {
    "CharField":    {"max_length": "255"},
    "TextField":    {},
    "IntegerField": {},
    "DecimalField": {"max_digits": "10", "decimal_places": "2"},
    "BooleanField": {"default": "False"},
    "DateTimeField": {"auto_now_add": "False", "auto_now": "False"},
    "ForeignKey":   {"on_delete": "models.CASCADE", "null": "False", "blank": "False"},
}

FK_ON_DELETE_CHOICES = [
    "models.CASCADE",
    "models.SET_NULL",
    "models.PROTECT",
    "models.SET_DEFAULT",
    "models.DO_NOTHING",
]

# ── Noms réservés ────────────────────────────────────────────────────────────
RESERVED_NAMES = {
    "admin", "auth", "contenttypes", "sessions", "messages",
    "staticfiles", "sites", "django", "test", "tests",
    "config", "settings", "urls", "wsgi", "asgi", "manage",
    "apps", "migrations", "static", "media", "templates",
    "rest_framework", "drf_spectacular",
    # Python builtins courants
    "id", "type", "list", "dict", "set", "tuple", "str", "int",
    "float", "bool", "None", "True", "False", "class", "import",
    "from", "as", "return", "if", "else", "elif", "for", "while",
    "with", "try", "except", "finally", "raise", "pass", "break",
    "continue", "def", "lambda", "yield", "async", "await",
    "global", "nonlocal", "del", "in", "is", "not", "and", "or",
}

# ── Config file ──────────────────────────────────────────────────────────────
DJMAKER_CONFIG_FILE = ".djmaker.json"

# ── Limites ──────────────────────────────────────────────────────────────────
MAX_PROJECT_NAME_LENGTH = 50
MAX_APP_NAME_LENGTH = 30
MAX_MODEL_NAME_LENGTH = 40
MAX_FIELD_NAME_LENGTH = 50
