# backend/urls.py

from django.contrib import admin
from django.urls import path
from . import views

urlpatterns = [
    # --- Admin ---
    path('admin/', admin.site.urls),

    # --- Static Pages / Frontend ---
    path('', views.auth_page, name='auth_page'),
    path('home/', views.home, name='home'),
    path('login/', views.login_page, name='login'),
    path('signup/', views.signup_page, name='signup'),
    path('career-guide/', views.career_guide, name='career_guide'),
    path('profile/', views.user_profile, name='user_profile'),
    path('quiz/', views.quiz_page, name='quiz_page'),
    path('college-compass/', views.college_compass_page, name='college_compass'),
    path('learning-path/', views.learning_path_page, name='learning_path'),

    # --- API Endpoints (Signup / Quiz / Skills) ---
    path('api/signup/', views.SignupView.as_view(), name='api_signup'),
    path('api/submit_quiz/', views.QuizSubmitView.as_view(), name='api_submit_quiz'),
    path('api/save_skills/', views.SkillsInterestsView.as_view(), name='api_save_skills'),

    # --- Chatbot / Career AI ---
    path('api/gemini_chatbot/', views.gemini_chatbot, name='gemini_chatbot'),
    path('api/recommend/', views.recommend_view, name='recommend'),

    # --- Career Chat Session Management ---
    path('api/chats/', views.list_chats, name='list_chats'),
    path('api/chats/new/', views.new_chat, name='new_chat'),
    path('api/chats/<int:session_id>/', views.get_chat_history, name='chat_history'),
    path('api/chats/<int:session_id>/delete/', views.delete_chat, name='delete_chat'),

    # --- College Compass API & Sessions ---
    path('api/gemini_college/', views.gemini_college_prediction, name='gemini_college'),
    path('api/college-sessions/', views.list_college_sessions, name='list_college_sessions'),
    path('api/college-sessions/new/', views.new_college_session, name='new_college_session'),
    path('api/college-sessions/<int:session_id>/', views.get_college_history, name='get_college_history'),

    # --- Learning Path API & Sessions ---
    path('api/gemini_learning_path/', views.gemini_learning_path, name='gemini_learning_path'),
    path('api/learning-sessions/', views.list_learning_sessions, name='list_learning_sessions'),
    path('api/learning-sessions/<int:session_id>/', views.get_learning_history, name='get_learning_history'),
]
