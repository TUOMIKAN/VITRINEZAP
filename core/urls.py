from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path("service-worker.js", views.service_worker, name="service_worker"),

    # Accueil et boutiques
    path("", views.home, name="home"),
    path("connexion/", views.connexion, name="connexion"),
    path("deconnexion/", views.deconnexion, name="deconnexion"),
    
    path("mon-profil/", views.mon_profil, name="mon_profil"),
    # Espace vendeur
    path("vendeur/", views.vendeur, name="vendeur"),
    path("produits/ajouter/", views.produit_new, name="produit_new"),
    path("produits/<int:pk>/modifier/", views.produit_edit, name="produit_edit"),
    path("produits/<int:pk>/disponibilite/", views.toggle, name="toggle"),

    # QR Code
    path("qr/<slug:slug>/", views.qr, name="qr"),

    # Inscription
    path("inscription/client/", views.inscription_client, name="inscription_client"),
    path("inscription/vendeur/", views.inscription_vendeur, name="inscription_vendeur"),
    path("devenir-vendeur/", views.devenir_vendeur, name="devenir_vendeur"),

    # Validation de l'adresse e-mail
    path(
        "activation/<uidb64>/<token>/",
        views.activer_compte,
        name="activer_compte"
    ),
    path("boutique/nouvelle/", views.boutique_new, name="boutique_new"),
    path("boutique/<int:pk>/modifier/", views.boutique_edit, name="boutique_edit"),

    path("panier/", views.panier_voir, name="panier_voir"),
    path("panier/ajouter/<int:pk>/", views.panier_ajouter, name="panier_ajouter"),
    path("panier/modifier/", views.panier_modifier, name="panier_modifier"),
    path("panier/ajouter-mock/<str:pid>/", views.panier_ajouter_mock, name="panier_ajouter_mock"),

    path("commander/", views.commander, name="commander"),
    path("mes-commandes/", views.mes_commandes, name="mes_commandes"),
    path("mes-commandes/<int:pk>/", views.commande_detail, name="commande_detail"),
    path("vendeur/commandes/", views.commandes_vendeur, name="commandes_vendeur"),
    path("vendeur/commandes/<int:pk>/statut/", views.commande_statut, name="commande_statut"),

    path("recherche/", views.recherche, name="recherche"),
    path("favoris/", views.favoris_liste, name="favoris"),
    path("favoris/toggle/", views.favoris_toggle, name="favoris_toggle"),
    path("ville/", views.choisir_ville, name="choisir_ville"),
    path("produit/<str:pid>/", views.produit_detail_mock, name="produit_detail_mock"),
    path("boutique/<slug:slug>/", views.boutique_mock, name="boutique_mock"),
    path("<slug:slug>/", views.vitrine, name="vitrine"),

        # Mot de passe
    path("compte/mot-de-passe/", auth_views.PasswordChangeView.as_view(
        template_name="auth_form.html",
        extra_context={"titre": "Changer le mot de passe",
                       "intro": "Entrez votre ancien mot de passe, puis choisissez-en un nouveau.",
                       "bouton": "Enregistrer"}),
        name="password_change"),
    path("compte/mot-de-passe/ok/", auth_views.PasswordChangeDoneView.as_view(
        template_name="auth_message.html",
        extra_context={"icone": "✅", "titre": "Mot de passe modifié",
                       "texte": "Votre mot de passe a bien été changé."}),
        name="password_change_done"),

    path("compte/mot-de-passe-oublie/", auth_views.PasswordResetView.as_view(
        template_name="auth_form.html",
        email_template_name="emails/reset_email.txt",
        subject_template_name="emails/reset_sujet.txt",
        extra_context={"titre": "Mot de passe oublié",
                       "intro": "Entrez votre adresse e-mail : nous vous enverrons un lien pour choisir un nouveau mot de passe.",
                       "bouton": "Envoyer le lien"}),
        name="password_reset"),
    path("compte/mot-de-passe-oublie/envoye/", auth_views.PasswordResetDoneView.as_view(
        template_name="auth_message.html",
        extra_context={"icone": "📩", "titre": "Vérifiez votre e-mail",
                       "texte": "Si un compte correspond à cette adresse, un lien de réinitialisation vient d'être envoyé."}),
        name="password_reset_done"),
    path("compte/reinitialiser/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="auth_form.html",
        extra_context={"titre": "Nouveau mot de passe",
                       "intro": "Choisissez votre nouveau mot de passe.",
                       "bouton": "Valider"}),
        name="password_reset_confirm"),
    path("compte/reinitialiser/termine/", auth_views.PasswordResetCompleteView.as_view(
        template_name="auth_message.html",
        extra_context={"icone": "✅", "titre": "Mot de passe réinitialisé",
                       "texte": "Vous pouvez maintenant vous connecter avec votre nouveau mot de passe.",
                       "connexion": True}),
        name="password_reset_complete"),
]