from rest_framework.routers import DefaultRouter
from .api import BoutiqueViewSet, CategorieViewSet, ProduitViewSet

router = DefaultRouter()
router.register("boutiques", BoutiqueViewSet, basename="api-boutique")
router.register("categories", CategorieViewSet, basename="api-categorie")
router.register("produits", ProduitViewSet, basename="api-produit")

urlpatterns = router.urls
