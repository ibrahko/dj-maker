import sys
import questionary
from rich.console import Console

console = Console()

def check_cancel(result):
    """Quitte le CLI si l'utilisateur annule le prompt."""
    if result is None:
        console.print("\n[bold red]❌ Opération annulée par l'utilisateur.[/bold red]")
        sys.exit(1)
    return result

def ask_model_details() -> dict:
    """Demande le nom du modèle et ses champs interactifs."""
    
    # Validation : ne pas accepter de chaîne vide ou invalide pour un nom de classe
    model_name = check_cancel(questionary.text(
        "Quel est le nom du Modèle (en PascalCase, ex: Article, UserProfile) ?",
        validate=lambda text: True if len(text.strip()) > 0 and text.strip().isidentifier() else "Le nom du modèle ne peut pas être vide et doit être un nom de classe valide."
    ).ask())

    fields = []
    console.print(f"\n[bold cyan]-- Définition des attributs de {model_name} --[/bold cyan]")
    
    while True:
        # Demander si on veut ajouter un champ
        add_field = check_cancel(questionary.confirm(
            "Veux-tu ajouter un champ à ce modèle ?"
        ).ask())
        
        if not add_field:
            break
            
        field_name = check_cancel(questionary.text(
            "Nom de l'attribut (ex: title, content) :",
            validate=lambda text: True if len(text.strip()) > 0 and text.strip().isidentifier() else "Le nom de l'attribut ne peut pas être vide et doit être valide."
        ).ask())
        
        field_type = check_cancel(questionary.select(
            "Type de champ :",
            choices=[
                "CharField", 
                "TextField", 
                "IntegerField", 
                "DecimalField", 
                "BooleanField", 
                "DateTimeField", 
                "ForeignKey"
            ]
        ).ask())
        
        field_attrs = {}
        
        # Options spécifiques selon le type
        if field_type == "CharField":
            max_length = check_cancel(questionary.text("max_length ?", default="255").ask())
            field_attrs["max_length"] = max_length
            
        elif field_type == "ForeignKey":
            # ---> CORRECTION DE LA FOREIGN KEY <---
            related_model = check_cancel(questionary.text(
                "Modèle de destination ? (Format OBLIGATOIRE: 'nom_app.NomModele' ex: 'categorie.Categorie') :",
                validate=lambda text: True if "." in text and len(text.split(".")) == 2 else "Vous devez spécifier l'application et le modèle séparés par un point (ex: auth.User)."
            ).ask())
            
            on_delete = check_cancel(questionary.select(
                "Comportement on_delete :", 
                choices=["models.CASCADE", "models.SET_NULL", "models.PROTECT"]
            ).ask())
            
            field_attrs["_target"] = f"'{related_model}'" 
            field_attrs["on_delete"] = on_delete
            
        elif field_type == "DecimalField":
            field_attrs["max_digits"] = "10"
            field_attrs["decimal_places"] = "2"
            
        elif field_type == "DateTimeField":
            auto_now = check_cancel(questionary.confirm("auto_now_add=True ? (Date de création auto)").ask())
            if auto_now:
                field_attrs["auto_now_add"] = "True"
            
        # Options null et blank
        is_null = check_cancel(questionary.confirm("Peut-il être null en base (null=True) ?").ask())
        if is_null:
            field_attrs["null"] = "True"
            
        # Si c'est un BooleanField, blank=True n'est généralement pas pertinent de la même façon
        if field_type != "BooleanField":
            is_blank = check_cancel(questionary.confirm("Peut-il être vide dans les formulaires (blank=True) ?", default=is_null).ask())
            if is_blank:
                field_attrs["blank"] = "True"

        # On stocke le champ
        fields.append({
            "name": field_name.strip(),
            "type": field_type,
            "attributes": field_attrs
        })
        
    # LE DICTIONNAIRE RETOURNÉ EST TRÈS IMPORTANT
    return {
        "model_name": model_name.strip(),
        "model_name_lower": model_name.strip().lower(),
        "fields": fields
    }