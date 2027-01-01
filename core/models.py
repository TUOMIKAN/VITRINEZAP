from django.db import models
from django.utils.text import slugify

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver


import re
from urllib.parse import quote

class Boutique(models.Model):
    nom=models.CharField(max_length=150); slug=models.SlugField(unique=True,blank=True)
    logo=models.ImageField(upload_to="boutiques/",blank=True,null=True)
    whatsapp=models.CharField(max_length=30); couleur=models.CharField(max_length=7,default="#176b55")
    adresse=models.TextField(blank=True)
    proprietaire=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True,related_name="boutiques")
    def save(self,*a,**k):
        if not self.slug: self.slug=slugify(self.nom)
        super().save(*a,**k)
    def __str__(self): return self.nom
    def lien_whatsapp(self):
        texte = f"Bonjour {self.nom}, je vous contacte depuis VITRINEZAP."
        return f"https://wa.me/{numero_whatsapp(self.whatsapp)}?text={quote(texte)}"
class Categorie(models.Model):
    boutique=models.ForeignKey(Boutique,on_delete=models.CASCADE,related_name="categories")
    nom=models.CharField(max_length=100)
    class Meta: unique_together=("boutique","nom")
    def __str__(self): return self.nom
class Produit(models.Model):
    boutique=models.ForeignKey(Boutique,on_delete=models.CASCADE,related_name="produits")
    categorie=models.ForeignKey(Categorie,on_delete=models.SET_NULL,null=True,blank=True,related_name="produits")
    nom=models.CharField(max_length=160); description=models.TextField(blank=True)
    prix=models.DecimalField(max_digits=12,decimal_places=2)
    photo=models.ImageField(upload_to="produits/",blank=True,null=True)
    disponible=models.BooleanField(default=True)
    options=models.CharField(max_length=255,blank=True,help_text="Tailles, couleurs ou variantes séparées par des virgules")
    def __str__(self): return self.nom
    def liste_options(self):
        return [o.strip() for o in self.options.split(",") if o.strip()]
    def lien_whatsapp(self):
        texte = (
            f"Bonjour {self.boutique.nom}, je souhaite commander : "
            f"{self.nom} ({self.prix:.0f} F). Vu sur VITRINEZAP."
        )
        return f"https://wa.me/{numero_whatsapp(self.boutique.whatsapp)}?text={quote(texte)}"

class Profil(models.Model):
    ROLES = [
        ("vendeur", "Vendeur"),
        ("client", "Client"),
    ]

    utilisateur = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profil"
    )

    role = models.CharField(
        max_length=20,
        choices=ROLES,
        default="client"
    )

    telephone = models.CharField(max_length=30, blank=True)
    adresse = models.TextField(blank=True)

    def __str__(self):
        return f"{self.utilisateur.username} - {self.role}"


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def creer_profil_utilisateur(sender, instance, created, **kwargs):
    if created:
        Profil.objects.create(utilisateur=instance)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def sauvegarder_profil_utilisateur(sender, instance, **kwargs):
    if hasattr(instance, "profil"):
        instance.profil.save()


def numero_whatsapp(numero):
    chiffres = re.sub(r"\D", "", numero or "")
    if chiffres.startswith("00"):
        chiffres = chiffres[2:]
    elif chiffres.startswith("0"):
        chiffres = settings.WHATSAPP_INDICATIF + chiffres
    return chiffres

class Commande(models.Model):
    STATUTS = [
        ("attente", "En attente"),
        ("confirmee", "Confirmée"),
        ("livree", "Livrée"),
        ("annulee", "Annulée"),
    ]

    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="commandes")
    boutique = models.ForeignKey(Boutique, on_delete=models.CASCADE, related_name="commandes")
    statut = models.CharField(max_length=20, choices=STATUTS, default="attente")
    telephone = models.CharField(max_length=30)
    adresse_livraison = models.TextField(blank=True)
    note = models.TextField(blank=True)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date"]

    def total(self):
        return sum(l.sous_total() for l in self.lignes.all())

    def resume_texte(self):
        return "\n".join(
            f"- {l.quantite} × {l.nom}" + (f" ({l.option})" if l.option else "")
            for l in self.lignes.all()
        )

    def lien_whatsapp_boutique(self):
        texte = (
            f"Bonjour {self.boutique.nom}, je viens de passer la commande "
            f"n°{self.pk} sur VITRINEZAP :\n{self.resume_texte()}\n"
            f"Total : {self.total():.0f} F\n"
            f"Livraison : {self.adresse_livraison}\nTéléphone : {self.telephone}"
        )
        return f"https://wa.me/{numero_whatsapp(self.boutique.whatsapp)}?text={quote(texte)}"

    def lien_whatsapp_client(self):
        prenom = self.client.first_name or self.client.username
        texte = (
            f"Bonjour {prenom}, ici {self.boutique.nom}. "
            f"Au sujet de votre commande n°{self.pk} sur VITRINEZAP "
            f"({self.total():.0f} F) :"
        )
        return f"https://wa.me/{numero_whatsapp(self.telephone)}?text={quote(texte)}"

    def __str__(self):
        return f"Commande n°{self.pk} - {self.boutique}"


class LigneCommande(models.Model):
    commande = models.ForeignKey(Commande, on_delete=models.CASCADE, related_name="lignes")
    produit = models.ForeignKey(Produit, on_delete=models.SET_NULL, null=True, blank=True)
    nom = models.CharField(max_length=160)
    prix = models.DecimalField(max_digits=12, decimal_places=2)
    option = models.CharField(max_length=100, blank=True)
    quantite = models.PositiveIntegerField(default=1)

    def sous_total(self):
        return self.prix * self.quantite