from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile


def optimiser_image(fichier, taille_max=1200, qualite=78):
    if not isinstance(fichier, UploadedFile):
        return fichier

    image = Image.open(fichier)
    image = ImageOps.exif_transpose(image)

    image.thumbnail(
        (taille_max, taille_max),
        Image.Resampling.LANCZOS
    )

    if "A" in image.getbands():
        image = image.convert("RGBA")
    else:
        image = image.convert("RGB")

    sortie = BytesIO()
    image.save(
        sortie,
        format="WEBP",
        quality=qualite,
        method=6
    )

    nom = Path(fichier.name).stem + ".webp"

    return ContentFile(sortie.getvalue(), name=nom)
