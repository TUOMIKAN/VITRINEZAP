from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from .models import Boutique, Categorie, Produit
from .serializers import BoutiqueSerializer, CategorieSerializer, ProduitSerializer


class PublicReadOnlyViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]


class BoutiqueViewSet(PublicReadOnlyViewSet):
    queryset = Boutique.objects.all().order_by("nom")
    serializer_class = BoutiqueSerializer
    lookup_field = "slug"


class CategorieViewSet(PublicReadOnlyViewSet):
    queryset = Categorie.objects.select_related("boutique").all().order_by("nom")
    serializer_class = CategorieSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        slug = self.request.query_params.get("boutique")
        return queryset.filter(boutique__slug=slug) if slug else queryset


class ProduitViewSet(PublicReadOnlyViewSet):
    queryset = Produit.objects.select_related("boutique", "categorie").filter(disponible=True)
    serializer_class = ProduitSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        slug = self.request.query_params.get("boutique")
        categorie = self.request.query_params.get("categorie")
        recherche = self.request.query_params.get("q")
        if slug:
            queryset = queryset.filter(boutique__slug=slug)
        if categorie:
            queryset = queryset.filter(categorie_id=categorie)
        if recherche:
            queryset = queryset.filter(nom__icontains=recherche)
        return queryset.order_by("nom")
