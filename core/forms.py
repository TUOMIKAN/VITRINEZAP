from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.utils.text import slugify
from .models import Profil, Boutique
from .image_utils import optimiser_image

class InscriptionForm(forms.ModelForm):
    nom = forms.CharField(max_length=150, label="Nom complet")
    email = forms.EmailField(label="Adresse e-mail")
    telephone = forms.CharField(max_length=30, label="Téléphone")
    adresse = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
        label="Adresse",
    )
    password = forms.CharField(label="Mot de passe", widget=forms.PasswordInput)
    confirmation = forms.CharField(
        label="Confirmer le mot de passe", widget=forms.PasswordInput
    )

    class Meta:
        model = User
        fields = ["username"]

    def __init__(self, *args, **kwargs):
        self.role = kwargs.pop("role", "client")
        super().__init__(*args, **kwargs)

        self.fields["username"].label = "Nom d'utilisateur"
        self.fields["username"].help_text = ""

        self.order_fields([
            "nom", "username", "email", "telephone",
            "adresse", "password", "confirmation",
        ])

        textes = {
            "nom": "Ex. : TUO Christ",
            "username": "Choisissez un identifiant",
            "email": "exemple@email.com",
            "telephone": "Ex. : 07 00 00 00 00",
            "adresse": "Votre adresse (facultatif)",
            "password": "Minimum 8 caractères",
            "confirmation": "Retapez le mot de passe",
        }
        for nom, champ in self.fields.items():
            champ.widget.attrs["class"] = "form-control"
            champ.widget.attrs["placeholder"] = textes.get(nom, "")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Cette adresse e-mail est déjà utilisée.")
        return email

    def clean(self):
        data = super().clean()
        mdp = data.get("password")
        if mdp and mdp != data.get("confirmation"):
            self.add_error("confirmation", "Les mots de passe ne correspondent pas.")
        elif mdp:
            try:
                validate_password(mdp)
            except forms.ValidationError as e:
                self.add_error("password", e)
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["nom"]
        user.set_password(self.cleaned_data["password"])
        user.is_active = False
        user.save()
        profil = user.profil
        profil.role = self.role
        profil.telephone = self.cleaned_data["telephone"]
        profil.adresse = self.cleaned_data.get("adresse", "")
        profil.save()
        return user



RESERVES = {
    "vendeur", "connexion", "deconnexion", "inscription", "activation",
    "produits", "qr", "admin", "api", "boutique", "client", "static", "media",
}


class BoutiqueForm(forms.ModelForm):
    class Meta:
        model = Boutique
        fields = ["nom", "logo", "whatsapp", "couleur", "adresse"]
        labels = {
            "nom": "Nom de la boutique",
            "logo": "Logo",
            "whatsapp": "Numéro WhatsApp",
            "couleur": "Couleur de la boutique",
            "adresse": "Adresse",
        }
        widgets = {
            "couleur": forms.TextInput(attrs={"type": "color"}),
            "adresse": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nom, champ in self.fields.items():
            classe = "form-control form-control-color" if nom == "couleur" else "form-control"
            champ.widget.attrs["class"] = classe
        self.fields["whatsapp"].widget.attrs["placeholder"] = "Ex. : 2250700000000"

    def clean_logo(self):
        logo = self.cleaned_data.get("logo")
        if logo:
            return optimiser_image(logo)
        return logo

    def clean_nom(self):
        nom = self.cleaned_data["nom"].strip()
        base = slugify(nom)
        if not base or base in RESERVES:
            raise forms.ValidationError("Ce nom n'est pas disponible, choisis-en un autre.")
        return nom

    def save(self, commit=True):
        boutique = super().save(commit=False)
        if not boutique.slug:
            base = slugify(boutique.nom)
            slug, i = base, 2
            while Boutique.objects.filter(slug=slug).exists():
                slug = f"{base}-{i}"
                i += 1
            boutique.slug = slug
        if commit:
            boutique.save()
        return boutique



class CommandeForm(forms.Form):
    telephone = forms.CharField(max_length=30, label="Téléphone")
    adresse_livraison = forms.CharField(
        label="Adresse de livraison", widget=forms.Textarea(attrs={"rows": 3})
    )
    note = forms.CharField(
        label="Note pour le vendeur (facultatif)", required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for champ in self.fields.values():
            champ.widget.attrs["class"] = "form-control"



class InformationsUtilisateurForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "email"]
        labels = {
            "first_name": "Nom complet",
            "email": "Adresse e-mail",
        }

    def clean_email(self):
        email = self.cleaned_data["email"].lower()

        if User.objects.filter(email__iexact=email).exclude(
            pk=self.instance.pk
        ).exists():
            raise forms.ValidationError(
                "Cette adresse e-mail est déjà utilisée."
            )

        return email


class ProfilUtilisateurForm(forms.ModelForm):
    class Meta:
        model = Profil
        fields = ["telephone", "adresse"]
        labels = {
            "telephone": "Numéro de téléphone",
            "adresse": "Adresse",
        }
        widgets = {
            "adresse": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for champ in self.fields.values():
            champ.widget.attrs["class"] = "form-control"