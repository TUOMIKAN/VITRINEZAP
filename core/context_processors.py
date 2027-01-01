from .models import Boutique, Categorie, Produit, Commande
from django.contrib.auth import get_user_model


def admin_dashboard(request):
    if not request.path.startswith("/admin/") or not request.user.is_staff:
        return {}

    User = get_user_model()

    return {
        "vz_total_boutiques": Boutique.objects.count(),
        "vz_total_categories": Categorie.objects.count(),
        "vz_total_produits": Produit.objects.count(),
        "vz_total_utilisateurs": User.objects.count(),
        "vz_produits_recents": Produit.objects.select_related(
            "boutique"
        ).order_by("-id")[:5],
        "vz_boutiques_recentes": Boutique.objects.order_by("-id")[:5],
    }


def panier(request):
    count = sum(request.session.get("panier", {}).values())
    count += sum(request.session.get("panier_mock", {}).values())
    return {"panier_count": count}


def marketplace(request):
    favoris = request.session.get("favoris", [])
    ville = request.session.get("ville", "Yamoussoukro")
    villes = [
        "Yamoussoukro", "Abidjan", "Bouaké", "Daloa", "San-Pédro",
        "Korhogo", "Man", "Gagnoa", "Abengourou", "Divo",
    ]
    notif_count = 0
    if request.user.is_authenticated:
        notif_count = Commande.objects.filter(client=request.user).exclude(statut="attente").count()
    return {
        "favoris_ids": favoris,
        "favoris_count": len(favoris),
        "ville_active": ville,
        "villes_disponibles": villes,
        "notif_count": notif_count,
        "nav_categories": [
            {"nom": "Mode", "icon": "fa-shirt"},
            {"nom": "Électronique", "icon": "fa-laptop"},
            {"nom": "Maison & Déco", "icon": "fa-couch"},
            {"nom": "Beauté & Santé", "icon": "fa-spa"},
            {"nom": "Sports", "icon": "fa-futbol"},
            {"nom": "Enfants", "icon": "fa-child"},
        ],
    }