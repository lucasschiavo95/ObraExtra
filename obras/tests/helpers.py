from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image


def photo():
    stream = BytesIO()
    Image.new("RGB", (64, 64), "green").save(stream, format="PNG")
    return SimpleUploadedFile("obra.png", stream.getvalue(), "image/png")
