from functools import wraps
from io import BytesIO

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, logger
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import PermissionDenied
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import (
    urlsafe_base64_encode, urlsafe_base64_decode, url_has_allowed_host_and_scheme,
)
from django.views.decorators.http import require_POST
from .forms import (
    InscriptionForm,
    BoutiqueForm,
    CommandeForm,
    InformationsUtilisateurForm,
    ProfilUtilisateurForm,
)
from .models import Boutique, Categorie, Produit, Commande, LigneCommande
from .image_utils import optimiser_image


# ---------- Outils (doivent rester en haut) ----------

def boutiques_de(user):
    if user.is_staff:
        return Boutique.objects.all()
    return Boutique.objects.filter(proprietaire=user)


def vendeur_requis(vue):
    @wraps(vue)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("connexion")
        profil = getattr(request.user, "profil", None)
        if request.user.is_staff or (profil and profil.role == "vendeur"):
            return vue(request, *args, **kwargs)
        raise PermissionDenied
    return wrapper


# ---------- Pages publiques ----------

from decimal import Decimal
import json

VILLES_CI = [
    "Yamoussoukro", "Abidjan", "Bouaké", "Daloa", "San-Pédro",
    "Korhogo", "Man", "Gagnoa", "Abengourou", "Divo",
]

CATEGORIES_MOCK = [
    {"nom": "Mode", "icon": "fa-shirt", "image": "https://images.unsplash.com/photo-1445205170230-053b83016050?w=600&q=80&auto=format&fit=crop"},
    {"nom": "Électronique", "icon": "fa-laptop", "image": "https://images.unsplash.com/photo-1498049794561-7780e7231661?w=600&q=80&auto=format&fit=crop"},
    {"nom": "Maison & Déco", "icon": "fa-couch", "image": "https://images.unsplash.com/photo-1618221195710-dd6b41faaea6?w=600&q=80&auto=format&fit=crop"},
    {"nom": "Beauté & Santé", "icon": "fa-spa", "image": "https://images.unsplash.com/photo-1596462502278-27bfdc403348?w=600&q=80&auto=format&fit=crop"},
    {"nom": "Sports", "icon": "fa-futbol", "image": "https://images.unsplash.com/photo-1517836357463-d25dfeac3438?w=600&q=80&auto=format&fit=crop"},
    {"nom": "Enfants", "icon": "fa-child", "image": "https://images.unsplash.com/photo-1515488042361-ee00e0ddd4e4?w=600&q=80&auto=format&fit=crop"},
]

BOUTIQUES_MOCK = [
    {"slug": "fashion-plus", "nom": "Fashion Plus", "categorie": "Mode", "note": 4.8, "avis": "1.2k", "ville": "Yamoussoukro",
     "image": "https://images.unsplash.com/photo-1441984904996-e0b6ba687e04?w=900&q=80&auto=format&fit=crop"},
    {"slug": "techpro-ci", "nom": "TechPro CI", "categorie": "Électronique", "note": 4.7, "avis": "856", "ville": "Yamoussoukro",
     "image": "https://images.unsplash.com/photo-1531297484001-80022131f5a1?w=900&q=80&auto=format&fit=crop"},
    {"slug": "deco-maison", "nom": "Déco Maison", "categorie": "Maison & Déco", "note": 4.6, "avis": "720", "ville": "Yamoussoukro",
     "image": "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?w=900&q=80&auto=format&fit=crop"},
    {"slug": "beaute-zen", "nom": "Beauté Zen", "categorie": "Beauté & Santé", "note": 4.7, "avis": "643", "ville": "Yamoussoukro",
     "image": "https://images.unsplash.com/photo-1522335789203-aabd1fc54bc9?w=900&q=80&auto=format&fit=crop"},
]

PRODUITS_MOCK = [
    {"id": "m1", "nom": "Baskets Nike Style", "prix": 18000, "ancien_prix": None, "boutique": "Fashion Plus", "categorie": "Mode",
     "badge": "Top vente", "image": "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=800&q=80&auto=format&fit=crop",
     "description": "Baskets tendance, confortables et légères, parfaites pour le quotidien."},
    {"id": "m2", "nom": "Sac à main élégant", "prix": 25000, "ancien_prix": 31000, "boutique": "Déco Maison", "categorie": "Mode",
     "badge": "Promo -20%", "image": "https://images.unsplash.com/photo-1584917865442-de89df76afd3?w=800&q=80&auto=format&fit=crop",
     "description": "Sac à main chic pour toutes vos occasions, finition soignée."},
    {"id": "m3", "nom": "Casque Bluetooth", "prix": 42000, "ancien_prix": None, "boutique": "TechPro CI", "categorie": "Électronique",
     "badge": "Nouveau", "image": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=800&q=80&auto=format&fit=crop",
     "description": "Casque sans fil avec son immersif et batterie longue durée."},
    {"id": "m4", "nom": "Montre connectée", "prix": 28000, "ancien_prix": None, "boutique": "TechPro CI", "categorie": "Électronique",
     "badge": "Top vente", "image": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=800&q=80&auto=format&fit=crop",
     "description": "Suivez votre activité et vos notifications avec style."},
    {"id": "m5", "nom": "Ensemble décoration salon", "prix": 35000, "ancien_prix": 42000, "boutique": "Déco Maison", "categorie": "Maison & Déco",
     "badge": "Promo -17%", "image": "https://images.unsplash.com/photo-1513519245088-0e12902e5a38?w=800&q=80&auto=format&fit=crop",
     "description": "Accessoires déco pour un salon chaleureux et moderne."},
    {"id": "m6", "nom": "Parfum & soins visage", "prix": 15000, "ancien_prix": None, "boutique": "Beauté Zen", "categorie": "Beauté & Santé",
     "badge": "Nouveau", "image": "https://images.unsplash.com/photo-1571781926291-c477ebfd024b?w=800&q=80&auto=format&fit=crop",
     "description": "Routine beauté complète pour une peau éclatante."},
    {"id": "m7", "nom": "Tenue sport homme", "prix": 20000, "ancien_prix": None, "boutique": "Fashion Plus", "categorie": "Sports",
     "badge": "Top vente", "image": "https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?w=800&q=80&auto=format&fit=crop",
     "description": "Tenue de sport respirante, idéale pour l'entraînement."},
    {"id": "m8", "nom": "Jouet éducatif enfant", "prix": 12000, "ancien_prix": None, "boutique": "Déco Maison", "categorie": "Enfants",
     "badge": "Nouveau", "image": "https://images.unsplash.com/photo-1566576912321-d58ddd7a6088?w=800&q=80&auto=format&fit=crop",
     "description": "Jouet ludique et éducatif pour stimuler la créativité."},
]


def _mock_produit(pid):
    for p in PRODUITS_MOCK:
        if p["id"] == pid:
            return p
    return None


def _mock_boutique(slug):
    for b in BOUTIQUES_MOCK:
        if b["slug"] == slug:
            return b
    return None


def _mock_boutique_slug(nom):
    for b in BOUTIQUES_MOCK:
        if b["nom"] == nom:
            return b["slug"]
    return ""

def _boutiques_affichage(ville=None):
    reels = list(Boutique.objects.all()[:12])
    items = []
    for b in reels:
        items.append({
            "slug": b.slug, "nom": b.nom, "categorie": "Boutique locale",
            "note": 4.8, "avis": "Nouveau", "ville": (b.adresse or ville or "Côte d'Ivoire"),
            "image": b.logo.url if b.logo else "https://images.unsplash.com/photo-1472851294608-062f824d29cc?w=900&q=80&auto=format&fit=crop",
            "is_real": True, "url": f"/{b.slug}/",
        })
    # compléter avec les boutiques mock pour une vitrine riche
    for b in BOUTIQUES_MOCK:
        if ville and ville.lower() not in b["ville"].lower() and b["ville"] != "Yamoussoukro":
            continue
        items.append({**b, "is_real": False, "url": f"/boutique/{b['slug']}/"})
    return items


def home(request):
    q = request.GET.get("q", "").strip()
    categorie = request.GET.get("categorie", "").strip()
    ville = request.session.get("ville", "Yamoussoukro")

    produits_reels = Produit.objects.select_related("boutique", "categorie").filter(disponible=True)
    if q:
        produits_reels = produits_reels.filter(nom__icontains=q)
    if categorie:
        produits_reels = produits_reels.filter(categorie__nom__icontains=categorie)
    produits_reels = list(produits_reels[:12])

    produits_cards = []
    for p in produits_reels:
        produits_cards.append({
            "id": f"db-{p.id}", "nom": p.nom, "prix": int(p.prix),
            "ancien_prix": None, "boutique": p.boutique.nom,
            "categorie": p.categorie.nom if p.categorie else "",
            "badge": "Disponible", "image": p.photo.url if p.photo else "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=800&q=80&auto=format&fit=crop",
            "url": f"/{p.boutique.slug}/", "is_real": True, "boutique_slug": p.boutique.slug,
        })
    for p in PRODUITS_MOCK:
        if q and q.lower() not in p["nom"].lower() and q.lower() not in p["categorie"].lower() and q.lower() not in p["boutique"].lower():
            continue
        if categorie and categorie.lower() != p["categorie"].lower():
            continue
        produits_cards.append({**p, "url": f"/produit/{p['id']}/", "is_real": False, "boutique_slug": _mock_boutique_slug(p["boutique"])})

    boutiques = _boutiques_affichage(ville)
    if q:
        boutiques = [b for b in boutiques if q.lower() in b["nom"].lower() or q.lower() in b.get("categorie","").lower()] or boutiques[:4]

    return render(request, "home.html", {
        "boutiques": boutiques[:4],
        "produits_populaires": produits_cards[:8],
        "categories_mock": CATEGORIES_MOCK,
        "q": q,
        "categorie_active": categorie,
        "hero_slides": [0, 1, 2],
    })




def vitrine(request, slug):
    b = get_object_or_404(Boutique, slug=slug)
    produits = b.produits.select_related("categorie").all()
    cat = request.GET.get("categorie")
    q = request.GET.get("q", "")
    if cat:
        produits = produits.filter(categorie_id=cat)
    if q:
        produits = produits.filter(nom__icontains=q)
    return render(request, "vitrine.html", {
        "b": b,
        "produits": produits,
        "categories": b.categories.all(),
        "cat": cat,
        "q": q,
        "is_mock": False,
    })


def boutique_mock(request, slug):
    b = _mock_boutique(slug)
    if not b:
        return redirect("home")
    q = request.GET.get("q", "").strip()
    cat = request.GET.get("categorie", "").strip()
    produits = [p for p in PRODUITS_MOCK if p["boutique"] == b["nom"]]
    if q:
        produits = [p for p in produits if q.lower() in p["nom"].lower()]
    if cat:
        produits = [p for p in produits if cat.lower() == p["categorie"].lower()]
    cats = sorted({p["categorie"] for p in PRODUITS_MOCK if p["boutique"] == b["nom"]})
    # adapt to template shape
    boutique_obj = type("B", (), {
        "nom": b["nom"], "slug": b["slug"], "adresse": b["ville"] + ", Côte d'Ivoire",
        "whatsapp": "2250700000000", "logo": None, "id": 0,
    })()
    class CatObj:
        def __init__(self, nom): self.id = nom; self.nom = nom
    return render(request, "vitrine.html", {
        "b": boutique_obj,
        "boutique_mock": b,
        "produits_mock": produits,
        "categories": [CatObj(c) for c in cats],
        "cat": cat, "q": q, "is_mock": True,
    })


def qr(request, slug):
    import qrcode
    get_object_or_404(Boutique, slug=slug)
    url = request.build_absolute_uri(reverse("vitrine", args=[slug]))
    img = qrcode.make(url)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return HttpResponse(buf.getvalue(), content_type="image/png")


def service_worker(request):
    from pathlib import Path
    path = Path(__file__).resolve().parent.parent / "static" / "service-worker.js"
    response = HttpResponse(path.read_text(encoding="utf-8"), content_type="application/javascript")
    response["Service-Worker-Allowed"] = "/"
    response["Cache-Control"] = "no-cache"
    return response


# ---------- Inscription, activation, connexion ----------

def envoyer_confirmation(request, user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    lien = request.build_absolute_uri(
        reverse("activer_compte", kwargs={"uidb64": uid, "token": token})
    )

    message = f"""
Bonjour {user.first_name},

Bienvenue sur VITRINEZAP !

Pour confirmer votre adresse e-mail, cliquez sur ce lien :

{lien}

Si vous n'êtes pas à l'origine de cette inscription,
ignorez ce message.

L'équipe VITRINEZAP
"""
    send_mail(
        "Confirmez votre adresse e-mail - VITRINEZAP",
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )
    return lien


def _inscription(request, role, titre):
    if role == "vendeur" and request.user.is_authenticated:
        profil = getattr(request.user, "profil", None)
        if profil and profil.role == "vendeur":
            return redirect("vendeur")
        return redirect("devenir_vendeur")

    form = InscriptionForm(request.POST or None, role=role)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        lien = None
        try:
            lien = envoyer_confirmation(request, user)
        except Exception:
            logger.exception("Échec d'envoi de l'e-mail de confirmation pour %s", user.email)
        return render(request, "verification_attente.html", {
            "email": user.email,
            "activation_lien": lien if settings.DEBUG else None,
        })
    return render(request, "inscription.html", {
        "form": form, "titre": titre, "role": role,
    })


def inscription_client(request):
    return _inscription(request, "client", "Créer un compte client")


def inscription_vendeur(request):
    return _inscription(request, "vendeur", "Créer un compte vendeur")


@login_required
def devenir_vendeur(request):
    profil = request.user.profil
    if request.method == "POST" or profil.role == "vendeur":
        profil.role = "vendeur"
        profil.save(update_fields=["role"])
        messages.success(
            request,
            "Votre compte vendeur est activé. Créez maintenant votre boutique.",
        )
        return redirect("boutique_new")
    return render(request, "devenir_vendeur.html")


def activer_compte(request, uidb64, token):
    User = get_user_model()
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.is_active = True
        user.save()
        return render(request, "compte_active.html")
    return render(request, "lien_invalide.html")


def connexion(request):
    form = AuthenticationForm(request, data=request.POST or None)
    for champ in form.fields.values():
        champ.widget.attrs["class"] = "form-control"

    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)

        suivant = request.GET.get("next")
        if suivant and url_has_allowed_host_and_scheme(
            suivant, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return redirect(suivant)

        if user.is_staff:
            return redirect("/admin/")

        profil = getattr(user, "profil", None)
        if profil and profil.role == "vendeur":
            return redirect("vendeur")
        return redirect("home")

    return render(request, "connexion.html", {
        "form": form,
        "titre": "Connexion à VITRINEZAP",
    })



@require_POST
def deconnexion(request):
    logout(request)
    return redirect("home")


# ---------- Espace vendeur ----------

class ProduitForm(forms.ModelForm):
    class Meta:
        model = Produit
        fields = ["boutique", "categorie", "nom", "description", "prix", "photo", "disponible", "options"]

    def __init__(self, *args, boutiques=None, **kwargs):
        super().__init__(*args, **kwargs)
        if boutiques is not None:
            self.fields["boutique"].queryset = boutiques
            self.fields["categorie"].queryset = Categorie.objects.filter(boutique__in=boutiques)
            
    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo:
            return optimiser_image(photo)
        return photo

@vendeur_requis
def vendeur(request):
    boutiques = boutiques_de(request.user)
    produits = Produit.objects.select_related("boutique").filter(boutique__in=boutiques)
    commandes = Commande.objects.filter(boutique__in=boutiques)

    ventes = LigneCommande.objects.filter(
        commande__boutique__in=boutiques, commande__statut="livree"
    ).aggregate(
        total=Sum(ExpressionWrapper(
            F("prix") * F("quantite"),
            output_field=DecimalField(max_digits=14, decimal_places=2),
        ))
    )["total"] or 0

    stats = {
        "commandes": commandes.count(),
        "attente": commandes.filter(statut="attente").count(),
        "ventes": ventes,
    }
    return render(request, "vendeur.html", {
        "boutiques": boutiques, "produits": produits, "stats": stats,
    })


@vendeur_requis
def produit_new(request):
    form = ProduitForm(request.POST or None, request.FILES or None,
                       boutiques=boutiques_de(request.user))
    if form.is_valid():
        form.save()
        messages.success(request, "Produit enregistré.")
        return redirect("vendeur")
    return render(request, "form.html", {"form": form, "titre": "Ajouter un produit"})


@vendeur_requis
def produit_edit(request, pk):
    boutiques = boutiques_de(request.user)
    p = get_object_or_404(Produit, pk=pk, boutique__in=boutiques)
    form = ProduitForm(request.POST or None, request.FILES or None,
                       instance=p, boutiques=boutiques)
    if form.is_valid():
        form.save()
        return redirect("vendeur")
    return render(request, "form.html", {"form": form, "titre": "Modifier le produit"})


@vendeur_requis
def toggle(request, pk):
    p = get_object_or_404(Produit, pk=pk, boutique__in=boutiques_de(request.user))
    p.disponible = not p.disponible
    p.save()
    return redirect("vendeur")


@vendeur_requis
def boutique_new(request):
    form = BoutiqueForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        boutique = form.save(commit=False)
        boutique.proprietaire = request.user
        boutique.save()
        messages.success(request, "Votre boutique a été créée.")
        return redirect("vendeur")
    return render(request, "form.html", {"form": form, "titre": "Créer ma boutique"})


@vendeur_requis
def boutique_edit(request, pk):
    boutique = get_object_or_404(boutiques_de(request.user), pk=pk)
    form = BoutiqueForm(request.POST or None, request.FILES or None, instance=boutique)
    if form.is_valid():
        form.save()
        messages.success(request, "Boutique mise à jour.")
        return redirect("vendeur")
    return render(request, "form.html", {"form": form, "titre": "Modifier ma boutique"})


def produit_detail_mock(request, pid):
    p = _mock_produit(pid)
    if not p:
        return redirect("home")
    b = _mock_boutique(_mock_boutique_slug(p["boutique"]))
    similaires = [x for x in PRODUITS_MOCK if x["categorie"] == p["categorie"] and x["id"] != p["id"]][:4]
    return render(request, "produit_detail.html", {"p": p, "boutique": b, "similaires": similaires})


@require_POST
def favoris_toggle(request):
    pid = request.POST.get("pid", "").strip()
    if not pid:
        return redirect(request.META.get("HTTP_REFERER", "/"))
    favoris = request.session.get("favoris", [])
    if pid in favoris:
        favoris.remove(pid)
        messages.success(request, "Produit retiré des favoris.")
    else:
        favoris.append(pid)
        messages.success(request, "Produit ajouté aux favoris.")
    request.session["favoris"] = favoris
    nxt = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
    return redirect(nxt)


def favoris_liste(request):
    ids = request.session.get("favoris", [])
    produits = [p for p in PRODUITS_MOCK if p["id"] in ids]
    # also DB products
    db_ids = []
    for i in ids:
        if i.startswith("db-"):
            try: db_ids.append(int(i.split("-",1)[1]))
            except ValueError: pass
    for prod in Produit.objects.filter(id__in=db_ids).select_related("boutique"):
        produits.append({
            "id": f"db-{prod.id}", "nom": prod.nom, "prix": int(prod.prix), "ancien_prix": None,
            "boutique": prod.boutique.nom, "categorie": "",
            "badge": "Disponible", "image": prod.photo.url if prod.photo else "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=800&q=80&auto=format&fit=crop",
            "url": f"/{prod.boutique.slug}/", "is_real": True,
        })
    return render(request, "favoris.html", {"produits": produits})


@require_POST
def choisir_ville(request):
    ville = request.POST.get("ville", "Yamoussoukro")
    if ville not in VILLES_CI:
        ville = "Yamoussoukro"
    request.session["ville"] = ville
    return redirect(request.META.get("HTTP_REFERER", "/"))


def recherche(request):
    # reuse home logic
    return home(request)


# ---------- Panier ----------

def lire_panier(request):
    panier = request.session.get("panier", {})
    ids = {int(cle.split("|")[0]) for cle in panier}
    produits = Produit.objects.select_related("boutique").in_bulk(ids)
    lignes, total = [], 0
    for cle, qte in panier.items():
        pid, _, option = cle.partition("|")
        p = produits.get(int(pid))
        if not p or not p.disponible:
            continue
        sous_total = p.prix * qte
        total += sous_total
        lignes.append({"cle": cle, "produit": p, "option": option,
                       "quantite": qte, "sous_total": sous_total})
    return lignes, total


def _lire_panier_mock(request):
    panier = request.session.get("panier_mock", {})
    lignes, total = [], 0
    for pid, qte in panier.items():
        p = _mock_produit(pid)
        if not p: 
            continue
        sous = p["prix"] * qte
        total += sous
        lignes.append({
            "cle": pid, "produit_nom": p["nom"], "boutique_nom": p["boutique"],
            "prix": p["prix"], "quantite": qte, "sous_total": sous,
            "image": p["image"], "option": "", "is_mock": True,
            "url": f"/produit/{p['id']}/",
        })
    return lignes, total


def panier_voir(request):
    lignes_db, total_db = lire_panier(request)
    lignes = []
    for l in lignes_db:
        lignes.append({
            "cle": l["cle"], "produit_nom": l["produit"].nom, "boutique_nom": l["produit"].boutique.nom,
            "prix": int(l["produit"].prix), "quantite": l["quantite"], "sous_total": int(l["sous_total"]),
            "image": l["produit"].photo.url if l["produit"].photo else "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=800&q=80&auto=format&fit=crop",
            "option": l["option"], "is_mock": False,
            "url": f"/{l['produit'].boutique.slug}/",
        })
    lignes_mock, total_mock = _lire_panier_mock(request)
    lignes.extend(lignes_mock)
    total = total_db + total_mock
    return render(request, "panier.html", {"lignes": lignes, "total": total})


@require_POST
def panier_ajouter(request, pk):
    p = get_object_or_404(Produit, pk=pk, disponible=True)
    option = request.POST.get("option", "").strip()
    if option not in p.liste_options():
        option = ""
    try:
        qte = max(1, min(int(request.POST.get("quantite", 1)), 99))
    except ValueError:
        qte = 1

    panier = request.session.get("panier", {})
    cle = f"{p.pk}|{option}"
    panier[cle] = min(panier.get(cle, 0) + qte, 99)
    request.session["panier"] = panier

    messages.success(request, f"« {p.nom} » a été ajouté au panier.")
    nxt = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if nxt:
        return redirect(nxt)
    return redirect("vitrine", slug=p.boutique.slug)


@require_POST
def panier_modifier(request):
    cle = request.POST.get("cle", "")
    action = request.POST.get("action")
    # mock cart
    if cle and not cle.split("|")[0].isdigit():
        panier = request.session.get("panier_mock", {})
        if cle in panier:
            if action == "plus":
                panier[cle] = min(panier[cle] + 1, 99)
            elif action == "moins":
                panier[cle] -= 1
            elif action == "retirer":
                panier[cle] = 0
            if panier.get(cle, 0) <= 0:
                del panier[cle]
        request.session["panier_mock"] = panier
        return redirect("panier_voir")

    panier = request.session.get("panier", {})
    if cle in panier:
        if action == "plus":
            panier[cle] = min(panier[cle] + 1, 99)
        elif action == "moins":
            panier[cle] -= 1
        elif action == "retirer":
            panier[cle] = 0
        if panier[cle] <= 0:
            del panier[cle]
    request.session["panier"] = panier
    return redirect("panier_voir")


@require_POST
def panier_ajouter_mock(request, pid):
    p = _mock_produit(pid)
    if not p:
        return redirect("home")
    try:
        qte = max(1, min(int(request.POST.get("quantite", 1)), 99))
    except ValueError:
        qte = 1
    panier = request.session.get("panier_mock", {})
    panier[pid] = min(panier.get(pid, 0) + qte, 99)
    request.session["panier_mock"] = panier
    messages.success(request, f"« {p['nom']} » a été ajouté au panier.")
    nxt = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/panier/"
    return redirect(nxt)



def notifier_vendeur(request, commande):
    proprietaire = commande.boutique.proprietaire
    if not proprietaire or not proprietaire.email:
        return

    lien = request.build_absolute_uri(reverse("commandes_vendeur"))
    message = f"""Bonjour {proprietaire.first_name or proprietaire.username},

Vous avez reçu une nouvelle commande (n°{commande.pk}) pour {commande.boutique.nom}.

{commande.resume_texte()}
Total : {commande.total():.0f} F

Client : {commande.client.first_name or commande.client.username}
Téléphone : {commande.telephone}
Livraison : {commande.adresse_livraison}

Gérez cette commande ici : {lien}

L'équipe VITRINEZAP
"""
    try:
        send_mail(
            f"Nouvelle commande n°{commande.pk} - {commande.boutique.nom}",
            message,
            settings.DEFAULT_FROM_EMAIL,
            [proprietaire.email],
            fail_silently=False,
        )
    except Exception:
        logger.exception("Échec de la notification de commande n°%s", commande.pk)
# ---------- Commandes ----------

@login_required
def commander(request):
    lignes, total = lire_panier(request)
    if not lignes:
        messages.error(request, "Votre panier est vide.")
        return redirect("panier_voir")

    profil = getattr(request.user, "profil", None)
    initial = {
        "telephone": profil.telephone if profil else "",
        "adresse_livraison": profil.adresse if profil else "",
    }
    form = CommandeForm(request.POST or None, initial=initial)

    if request.method == "POST" and form.is_valid():
        par_boutique = {}
        for l in lignes:
            par_boutique.setdefault(l["produit"].boutique, []).append(l)

        commandes_creees = []
        with transaction.atomic():
            for boutique, items in par_boutique.items():
                c = Commande.objects.create(
                    client=request.user,
                    boutique=boutique,
                    telephone=form.cleaned_data["telephone"],
                    adresse_livraison=form.cleaned_data["adresse_livraison"],
                    note=form.cleaned_data["note"],
                )
                LigneCommande.objects.bulk_create([
                    LigneCommande(
                        commande=c, produit=i["produit"], nom=i["produit"].nom,
                        prix=i["produit"].prix, option=i["option"], quantite=i["quantite"],
                    )
                    for i in items
                ])
                commandes_creees.append(c)

        for c in commandes_creees:
            notifier_vendeur(request, c)

        request.session["panier"] = {}
        messages.success(request, "Votre commande a bien été envoyée.")
        return redirect("mes_commandes")

    nb_boutiques = len({l["produit"].boutique_id for l in lignes})
    return render(request, "commander.html", {
        "form": form, "lignes": lignes, "total": total, "nb_boutiques": nb_boutiques,
    })


@login_required
def mes_commandes(request):
    commandes = request.user.commandes.select_related("boutique").prefetch_related("lignes")
    return render(request, "mes_commandes.html", {"commandes": commandes})


@login_required
def commande_detail(request, pk):
    c = get_object_or_404(Commande, pk=pk, client=request.user)
    return render(request, "commande_detail.html", {"c": c})


@vendeur_requis
def commandes_vendeur(request):
    commandes = (Commande.objects
                 .filter(boutique__in=boutiques_de(request.user))
                 .select_related("boutique", "client")
                 .prefetch_related("lignes"))
    return render(request, "commandes_vendeur.html", {
        "commandes": commandes, "statuts": Commande.STATUTS,
    })


@vendeur_requis
@require_POST
def commande_statut(request, pk):
    c = get_object_or_404(
        Commande,
        pk=pk,
        boutique__in=boutiques_de(request.user)
    )

    nouveau_statut = request.POST.get("statut")

    if nouveau_statut in dict(Commande.STATUTS):

        if nouveau_statut != c.statut:
            c.statut = nouveau_statut
            c.save(update_fields=["statut"])

            # Préparer l'e-mail du client
            email_client = c.client.email

            if email_client:
                prenom = c.client.first_name or c.client.username

                sujet = f"Mise à jour de votre commande n°{c.pk}"

                message = (
                    f"Bonjour {prenom},\n\n"
                    f"Votre commande n°{c.pk} auprès de "
                    f"{c.boutique.nom} vient d'être mise à jour.\n\n"
                    f"Nouveau statut : {c.get_statut_display()}\n"
                    f"Montant total : {c.total():.0f} F CFA\n\n"
                    f"Merci d'avoir utilisé VITRINEZAP !"
                )

                send_mail(
                    sujet,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [email_client],
                    fail_silently=True,
                )

            messages.success(
                request,
                f"Commande n°{c.pk} mise à jour."
            )
        else:
            messages.info(request, "Cette commande possède déjà ce statut.")

    return redirect("commandes_vendeur")

@login_required
def mon_profil(request):
    from django.db import transaction

    profil = request.user.profil

    if request.method == "POST":
        infos_form = InformationsUtilisateurForm(
            request.POST, instance=request.user
        )
        profil_form = ProfilUtilisateurForm(
            request.POST, instance=profil
        )

        if infos_form.is_valid() and profil_form.is_valid():
            with transaction.atomic():
                infos_form.save()
                profil_form.save()

            messages.success(request, "Votre profil a été mis à jour.")
            return redirect("mon_profil")
    else:
        infos_form = InformationsUtilisateurForm(instance=request.user)
        profil_form = ProfilUtilisateurForm(instance=profil)

    return render(request, "mon_profil.html", {
        "infos_form": infos_form,
        "profil_form": profil_form,
    })
