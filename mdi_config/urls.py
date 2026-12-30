from django.conf import settings
from django.urls import path
from django.views.generic import TemplateView
from django.views.static import serve
from mdi import views
from mdi.services.export import download
from mdi.views import autosave

from mdi_config.lifecycle import acknowledge, close

urlpatterns = [
    path("close/", close),
    path("closed/", acknowledge),
    path("settings/", TemplateView.as_view(template_name="settings.html")),
    path("palette/", views.palette),
    path("export/all/<str:fmt>/", download),
    path("export/<uuid:pk>/<str:fmt>/", download),
    path("data/", views.data_page),
    path("review/<uuid:pk>/", views.review),
    path("codex/", views.codex),
    path("decision/<uuid:pk>/", views.decide),
    path("quiz/", views.entry),
    path("project/<uuid:pk>/", views.attempt, name="attempt"),
    path("save/<uuid:pk>/<uuid:item_id>/", autosave),
    path("", TemplateView.as_view(template_name="home.html")),
    path("static/<path:path>", serve, {"document_root": settings.BASE / "mdi/static"}),
]
