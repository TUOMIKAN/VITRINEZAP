# VITRINEZAP — identité rouge

Version Web + PWA + API publique de VITRINEZAP, avec une identité visuelle rouge, blanche et noire.

## Identité visuelle
- Rouge principal : `#E50920`
- Rouge foncé : `#970018`
- Rouge profond : `#65000F`
- Blanc rosé : `#FFF8F8`
- Texte : `#171719`
- Logo : sac rouge avec éclair blanc.

## Installation Linux Mint / Ubuntu

```bash
python3 -m venv env
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Configurez `DATABASE_URL` et `DJANGO_SECRET_KEY` dans `.env`, puis :

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Ouvrez http://127.0.0.1:8000/

Administration Django : http://127.0.0.1:8000/admin/

## Fonctionnalités présentes dans cette archive
- Catalogue public et pages vitrines par boutique.
- Recherche et filtre par catégorie.
- Panier côté navigateur et préparation de commande via WhatsApp.
- Espace vendeur existant protégé par les permissions Django `is_staff`.
- Gestion des boutiques, catégories et produits via Django Admin.
- QR code pour les vitrines.
- PWA et API REST publique en lecture seule.

## Important : évolution multi-utilisateurs
Cette archive conserve les modèles et les règles d'accès de la version source. Elle applique la nouvelle identité graphique, mais ne constitue pas encore la livraison du système multi-vendeurs complet. La séparation stricte entre administrateur VITRINEZAP, vendeurs et clients nécessite une évolution dédiée des modèles, formulaires, vues, migrations et permissions. Ne supprimez pas votre ancienne base sans sauvegarde.
