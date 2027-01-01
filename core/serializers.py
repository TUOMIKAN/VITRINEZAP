from rest_framework import serializers
from .models import Boutique, Categorie, Produit


class BoutiqueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Boutique
        fields = ["id", "nom", "slug", "logo", "whatsapp", "couleur", "adresse"]


class CategorieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categorie
        fields = ["id", "boutique", "nom"]


class ProduitSerializer(serializers.ModelSerializer):
    boutique_nom = serializers.CharField(source="boutique.nom", read_only=True)
    categorie_nom = serializers.CharField(source="categorie.nom", read_only=True)

    class Meta:
        model = Produit
        fields = [
            "id", "boutique", "boutique_nom", "categorie", "categorie_nom",
            "nom", "description", "prix", "photo", "disponible", "options",
        ]
