from django.urls import path

from cv_pipeline import views

app_name = "cv_pipeline"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("nlpengine/", views.nlpengine, name="nlpengine"),
    path("process-cv", views.process_cv, name="process_cv"),
    path("career-match", views.career_match, name="career_match"),
    path("health", views.health, name="health"),
    path("taxonomy/stats", views.taxonomy_stats, name="taxonomy_stats"),
]
