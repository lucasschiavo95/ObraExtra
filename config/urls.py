from django.urls import include, path

from obras.admin import operations

urlpatterns = [
    path("admin/", operations.urls),
    path("", include("obras.urls")),
]
