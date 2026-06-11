from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import LoginForm

app_name = "recommender"

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(
        template_name='recommender/login.html',
        authentication_form=LoginForm,
        redirect_authenticated_user=True,
    ), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('scan/', views.scan_resume, name='scan_resume'),
    path('resume/<uuid:resume_id>/skills/', views.skills_result, name='skills_result'),
    path('resume/<uuid:resume_id>/explore/', views.explore_jobs, name='explore_jobs'),
    path('resume/<uuid:resume_id>/discover/', views.discover_jobs, name='discover_jobs'),
    path('resumes/', views.resume_manager, name='resume_manager'),
    path('resumes/<uuid:resume_id>/rename/', views.rename_resume, name='rename_resume'),
    path('resumes/<uuid:resume_id>/delete/', views.delete_resume, name='delete_resume'),
]
