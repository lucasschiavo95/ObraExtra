"""Normalização de uploads. As fotos nunca ficam em diretório público."""

from io import BytesIO

from django import forms
from PIL import Image, ImageOps


def normalize(upload, *, logo=False):
    if upload.size > 5 * 1024 * 1024:
        raise forms.ValidationError("Cada imagem pode ter até 5 MB.")
    try:
        with Image.open(upload, formats=["JPEG", "PNG", "WEBP"]) as original:
            if original.width * original.height > 20_000_000:
                raise forms.ValidationError("Escolha uma imagem com até 20 megapixels.")
            original.thumbnail((500, 240) if logo else (1600, 1600))
            image = ImageOps.exif_transpose(original).convert("RGBA")
            flat = Image.new("RGB", image.size, "white")
            flat.paste(image, mask=image.getchannel("A"))
            output = BytesIO()
            flat.save(output, format="JPEG", quality=86, optimize=True)
            return output.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise forms.ValidationError(
            "Escolha uma imagem JPEG, PNG ou WebP válida."
        ) from exc


class MultipleFiles(forms.ClearableFileInput):
    allow_multiple_selected = True


class PhotosField(forms.FileField):
    widget = MultipleFiles

    def clean(self, data, initial=None):
        files = data or []
        if len(files) > 4:
            raise forms.ValidationError("Escolha até quatro fotos.")
        return [normalize(upload) for upload in files]
