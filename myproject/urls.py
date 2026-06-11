"""Ujuzi Graph — root URL configuration."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include(("cv_pipeline.urls", "cv_pipeline"), namespace="cv_pipeline")),
    path("career/", include(("recommender.urls", "recommender"), namespace="recommender")),
]
