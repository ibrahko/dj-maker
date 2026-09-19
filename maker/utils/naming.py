"""
Utilitaires de conversion de noms pour dj-maker.
Convertit entre snake_case, PascalCase, camelCase, kebab-case, etc.
"""
import re


def to_snake_case(name: str) -> str:
    """UserProfile -> user_profile"""
    s1 = re.sub(r'(.)([A-Z][a-z]+)', r'\1_\2', name)
    result = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', s1).lower()
    return re.sub(r'[-\s]+', '_', result)


def to_pascal_case(name: str) -> str:
    """user_profile -> UserProfile"""
    return ''.join(word.capitalize() for word in re.split(r'[_\-\s]+', name) if word)


def to_camel_case(name: str) -> str:
    """user_profile -> userProfile"""
    pascal = to_pascal_case(name)
    return pascal[0].lower() + pascal[1:] if pascal else pascal


def to_kebab_case(name: str) -> str:
    """UserProfile -> user-profile"""
    return to_snake_case(name).replace('_', '-')


def to_plural(name: str) -> str:
    """Simple pluralisation anglaise (suffisant pour noms courants)."""
    name = name.lower()
    if name.endswith('s') or name.endswith('x') or name.endswith('z'):
        return name + 'es'
    if name.endswith('ch') or name.endswith('sh'):
        return name + 'es'
    if name.endswith('y') and len(name) > 1 and name[-2] not in 'aeiou':
        return name[:-1] + 'ies'
    return name + 's'


def app_label(app_name: str) -> str:
    """Retourne le label Django (snake_case minuscule)."""
    return to_snake_case(app_name).lower()


def model_class_name(name: str) -> str:
    """Assure le PascalCase pour un nom de modèle."""
    return to_pascal_case(name)


def url_prefix(app_name: str, is_api: bool = True) -> str:
    """products -> 'api/products/' (API) ou 'products/' (web)"""
    slug = to_snake_case(app_name).replace('_', '-')
    if is_api:
        return f"api/{slug}/"
    return f"{slug}/"
