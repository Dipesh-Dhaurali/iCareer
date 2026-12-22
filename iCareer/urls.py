from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from . import views

urlpatterns = [
    path("", views.landing_page, name="landing"),
    path(
        "internships/<int:pk>/",
        views.public_internship_detail,
        name="public_internship_detail",
    ),
    path("logout/", views.logout_view, name="logout"),
    path("student/", include("student.urls")),
    path("company/", include("company.urls")),
    path("admin/", admin.site.urls),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
