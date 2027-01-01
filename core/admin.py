from django.contrib import admin
from .models import Boutique, Categorie, Produit, Commande, LigneCommande


@admin.register(Boutique)
class BoutiqueAdmin(admin.ModelAdmin):
    list_display = ("nom", "slug", "proprietaire", "whatsapp", "couleur")
    list_filter = ("proprietaire",)
    search_fields = ("nom", "whatsapp", "adresse")
    list_per_page = 15
    ordering = ("nom",)

@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ("nom", "boutique")
    search_fields = ("nom", "boutique__nom")
    list_filter = ("boutique",)
    list_per_page = 15


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = ("nom", "boutique", "categorie", "prix", "disponible")
    search_fields = ("nom", "description", "boutique__nom")
    list_filter = ("disponible", "boutique", "categorie")
    list_editable = ("disponible",)
    list_per_page = 20


class LigneInline(admin.TabularInline):
    model = LigneCommande
    extra = 0


@admin.register(Commande)
class CommandeAdmin(admin.ModelAdmin):
    list_display = ("id", "boutique", "client", "statut", "date")
    list_filter = ("statut", "boutique")
    inlines = [LigneInline]