# core/views.py

import json
import logging
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponseBadRequest
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.views.decorators.csrf import csrf_exempt

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

import google.generativeai as genai

from .models import (
    ChatSession, ChatMessage,
    CollegePredictionSession, CollegePredictionMessage,
    LearningPathSession, LearningPathMessage,
    Student, QuizResult, SkillsInterests, UserProfile
)
from .serializers import StudentSerializer, QuizResultSerializer, SkillsInterestsSerializer
from .utils import CustomSignUpForm

logger = logging.getLogger(__name__)

# =================================
# Template Views
# =================================

def auth_page(request):
    login_form = AuthenticationForm()
    signup_form = CustomSignUpForm()
    return render(request, "auth_page.html", {"login_form": login_form, "signup_form": signup_form})

def login_page(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return redirect("home")
    return render(request, "login.html", {"form": form})

def signup_page(request):
    form = UserCreationForm()
    return render(request, "signup.html", {"form": form})

@login_required(login_url="login")
def home(request):
    return render(request, "home.html")

def career_guide(request):
    return render(request, "career_guide.html")

def quiz_page(request):
    return render(request, "quiz.html")

def user_profile(request):
    return render(request, "profile.html")

def college_compass_page(request):
    return render(request, "college_compass.html")

@login_required
def learning_path_page(request):
    student_data = {
        "name": "",
        "grade": "",
        "quiz_score": "",
        "error": None
    }

    try:
        # Fetch Student linked to the logged-in user
        student = Student.objects.get(user=request.user)
        student_data["name"] = student.user.get_full_name() or student.user.username
        student_data["grade"] = student.grade

        # Fetch latest quiz result
        profile = UserProfile.objects.filter(id=student.id).first()
        if profile:
            last_quiz = QuizResult.objects.filter(user_profile=profile).order_by("-created_at").first()
            if last_quiz:
                student_data["quiz_score"] = last_quiz.score
            else:
                student_data["error"] = "Quiz not taken yet."
        else:
            student_data["error"] = "User profile not found."

    except Student.DoesNotExist:
        student_data["error"] = "Student profile not found."

    return render(request, "learning_path.html", {"student_data": student_data})

# =================================
# API Views for Signup, Quiz, Skills
# =================================

class SignupView(APIView):
    def post(self, request):
        serializer = StudentSerializer(data=request.data)
        if serializer.is_valid():
            student = serializer.save()
            return Response({"id": student.id, "message": "Signup successful!"}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class QuizSubmitView(APIView):
    def post(self, request):
        student_id = request.data.get("student_id")
        try:
            score = int(request.data.get("score", 0))
        except (TypeError, ValueError):
            return Response({"error": "Invalid score"}, status=status.HTTP_400_BAD_REQUEST)

        student = Student.objects.filter(id=student_id).first()
        if not student:
            return Response({"error": "Student not found"}, status=status.HTTP_404_NOT_FOUND)

        grade = "C"
        if score >= 16: grade = "A"
        elif score >= 10: grade = "B"

        QuizResult.objects.create(student=student, score=score, grade=grade)
        return Response({"grade": grade, "message": "Quiz submitted successfully"}, status=status.HTTP_200_OK)

class SkillsInterestsView(APIView):
    def post(self, request):
        student_id = request.data.get("student_id")
        student = Student.objects.filter(id=student_id).first()
        if not student:
            return Response({"error": "Student not found"}, status=status.HTTP_404_NOT_FOUND)

        skills = request.data.get("skills", "")
        interests = request.data.get("interests", "")
        if isinstance(skills, (list, tuple)): skills = ", ".join(map(str, skills))
        if isinstance(interests, (list, tuple)): interests = ", ".join(map(str, interests))

        SkillsInterests.objects.create(student=student, skills=skills, interests=interests)
        student.profile_completed = True
        student.save(update_fields=["profile_completed"])
        return Response({"message": "Profile completed successfully"}, status=status.HTTP_200_OK)

# =================================
# Career Advisor Chatbot
# =================================

@csrf_exempt
def gemini_chatbot(request):
    if request.method != "POST":
        return JsonResponse({"reply": "Only POST allowed", "session_id": None}, status=405)
    try:
        payload = json.loads(request.body)
        user_message = str(payload.get("message", "")).strip()
        session_id = payload.get("session_id")
    except Exception:
        return JsonResponse({"reply": "Invalid request", "session_id": None}, status=400)
    if not user_message:
        return JsonResponse({"reply": "Empty message", "session_id": session_id}, status=400)

    session = ChatSession.objects.filter(id=session_id).first() if session_id else ChatSession.objects.create(title="New Chat")
    ChatMessage.objects.create(session=session, sender="user", text=user_message)

    prompt = f"""
You are a friendly AI career advisor for students.
- Short sentences, bullets, emojis.
- Suggest 1 small next step.
Student: {user_message}
AI:
"""
    try:
        api_key = getattr(settings, "GEMINI_API_KEY", None)
        if not api_key: raise ValueError("Missing GEMINI_API_KEY")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("models/gemini-pro-latest")
        response = model.generate_content(prompt)
        bot_text = getattr(response, "text", str(response))
    except Exception:
        logger.exception("Gemini API error")
        bot_text = "⚠️ AI service unavailable."

    ChatMessage.objects.create(session=session, sender="bot", text=bot_text)
    return JsonResponse({"reply": bot_text, "session_id": session.id})

@csrf_exempt
def recommend_view(request):
    if request.method != "POST":
        return JsonResponse({"reply": "Only POST allowed", "session_id": None}, status=405)
    try:
        payload = json.loads(request.body)
        user_input = str(payload.get("message", "")).strip().lower()
        session_id = payload.get("session_id")
    except Exception:
        return JsonResponse({"reply": "Invalid request", "session_id": None}, status=400)
    if not user_input:
        return JsonResponse({"reply": "Empty message", "session_id": session_id}, status=400)

    session = ChatSession.objects.filter(id=session_id).first() if session_id else ChatSession.objects.create(title="New Chat")
    ChatMessage.objects.create(session=session, sender="user", text=user_input)

    reply_map = {
        "10th": "After 10th, choose Inter (11th/12th), Diploma, or ITI. 🚀",
        "ssc": "After 10th, choose Inter (11th/12th), Diploma, or ITI. 🚀",
        "inter": "After Inter, UG courses like B.Tech, B.Com, or BA are good options. 🎓",
        "12th": "After Inter, UG courses like B.Tech, B.Com, or BA are good options. 🎓",
        "ug": "After UG, consider PG (M.Tech, MBA) or industry roles depending on goals. 🧭",
        "degree": "After UG, consider PG (M.Tech, MBA) or industry roles depending on goals. 🧭",
        "pg": "After PG you can aim for specialized jobs, research, or a Ph.D. 🔬",
        "masters": "After PG you can aim for specialized jobs, research, or a Ph.D. 🔬",
    }
    reply = next((v for k,v in reply_map.items() if k in user_input), "I can help! Tell me your current class or education stage.")
    ChatMessage.objects.create(session=session, sender="bot", text=reply)
    return JsonResponse({"reply": reply, "session_id": session.id})

# =================================
# Session Management (Career Chat)
# =================================

def list_chats(request):
    if request.method != "GET": return JsonResponse({"error":"Only GET allowed"}, status=405)
    sessions = ChatSession.objects.all().order_by("-created_at")
    data = [{"id":s.id, "title":s.title, "created_at":s.created_at.isoformat()} for s in sessions]
    return JsonResponse(data, safe=False)

def get_chat_history(request, session_id):
    if request.method != "GET": return JsonResponse({"error":"Only GET allowed"}, status=405)
    session = get_object_or_404(ChatSession, id=session_id)
    messages = session.messages.all().order_by("created_at")
    data = [{"sender":m.sender, "text":m.text, "created_at":m.created_at.isoformat()} for m in messages]
    return JsonResponse({"messages":data, "title":session.title})

@csrf_exempt
def new_chat(request):
    if request.method != "POST": return JsonResponse({"error":"Only POST allowed"}, status=405)
    session = ChatSession.objects.create(title="New Chat")
    return JsonResponse({"id":session.id, "title":session.title}, status=201)

@csrf_exempt
def delete_chat(request, session_id):
    if request.method != "DELETE": return JsonResponse({"error":"Only DELETE allowed"}, status=405)
    try:
        session = ChatSession.objects.get(id=session_id)
        session.delete()
        return JsonResponse({"success":True})
    except ChatSession.DoesNotExist:
        return JsonResponse({"error":"Chat not found"}, status=404)

# =================================
# College Compass API
# =================================

@csrf_exempt
def gemini_college_prediction(request):
    if request.method != "POST": return JsonResponse({"error":"Only POST allowed"}, status=405)
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error":"Invalid JSON"}, status=400)

    user_message = str(payload.get("message","")).strip()
    session_id = payload.get("session_id")
    if not user_message: return JsonResponse({"error":"Empty message"}, status=400)

    session = CollegePredictionSession.objects.filter(id=session_id).first() or CollegePredictionSession.objects.create(title="College Compass Session")
    CollegePredictionMessage.objects.create(session=session, sender="user", text=user_message)

    prompt = f"Student info and interests: {user_message}\nPredict suitable colleges and roadmap."
    try:
        api_key = getattr(settings, "GEMINI_API_KEY", None)
        if not api_key: raise ValueError("GEMINI_API_KEY not set")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("models/gemini-pro-latest")
        response = model.generate_content(prompt)
        bot_text = getattr(response, "text", str(response))
    except Exception:
        logger.exception("Gemini College API error")
        bot_text = "⚠️ AI service unavailable. Please try later."

    CollegePredictionMessage.objects.create(session=session, sender="bot", text=bot_text)
    return JsonResponse({"reply":bot_text,"session_id":session.id})

def list_college_sessions(request):
    if request.method != "GET": return JsonResponse({"error":"Only GET allowed"}, status=405)
    sessions = CollegePredictionSession.objects.all().order_by("-created_at")
    data = [{"id":s.id,"title":s.title,"created_at":s.created_at.isoformat()} for s in sessions]
    return JsonResponse(data, safe=False)

def get_college_history(request, session_id):
    if request.method != "GET": return JsonResponse({"error":"Only GET allowed"}, status=405)
    session = get_object_or_404(CollegePredictionSession, id=session_id)
    messages = session.messages.all().order_by("created_at")
    data = [{"sender":m.sender,"text":m.text,"created_at":m.created_at.isoformat()} for m in messages]
    return JsonResponse({"messages":data, "title":session.title})

@csrf_exempt
def new_college_session(request):
    if request.method != "POST": return JsonResponse({"error":"Only POST allowed"}, status=405)
    session = CollegePredictionSession.objects.create(title="College Compass Session")
    return JsonResponse({"id":session.id,"title":session.title}, status=201)

# =================================
# Learning Path API
# =================================

@csrf_exempt
def gemini_learning_path(request):
    if request.method != "POST": return JsonResponse({"error":"Only POST allowed"}, status=405)
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error":"Invalid JSON"}, status=400)

    student_name = str(payload.get("student_name","Student")).strip()
    quiz_result = payload.get("quiz_result",{})
    session_id = payload.get("session_id")

    if not quiz_result:
        return JsonResponse({"error":"Quiz result required"}, status=400)

    session = LearningPathSession.objects.filter(id=session_id).first() or LearningPathSession.objects.create(student_name=student_name)
    LearningPathMessage.objects.create(session=session, sender="user", text=f"Quiz Result: {json.dumps(quiz_result)}")

    prompt = f"""
You are a friendly school learning path AI.
Student Name: {student_name}
Quiz Result: {json.dumps(quiz_result)}
Provide a personalized learning path including topics, skills, roadmap, short bullets, emojis.
"""

    try:
        api_key = getattr(settings,"GEMINI_API_KEY",None)
        if not api_key: raise ValueError("GEMINI_API_KEY not set")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("models/gemini-pro-latest")
        response = model.generate_content(prompt)
        bot_text = getattr(response,"text",str(response))
    except Exception:
        logger.exception("Gemini Learning Path API error")
        bot_text = "⚠️ AI service unavailable. Please try later."

    LearningPathMessage.objects.create(session=session, sender="bot", text=bot_text)
    return JsonResponse({"reply":bot_text,"session_id":session.id})

def list_learning_sessions(request):
    sessions = LearningPathSession.objects.all().order_by("-created_at")
    data = [{"id":s.id,"student_name":s.student_name,"created_at":s.created_at.isoformat()} for s in sessions]
    return JsonResponse(data, safe=False)

def get_learning_history(request, session_id):
    session = get_object_or_404(LearningPathSession, id=session_id)
    messages = session.messages.all().order_by("created_at")
    data = [{"sender":m.sender,"text":m.text,"created_at":m.created_at.isoformat()} for m in messages]
    return JsonResponse({"messages":data,"student_name":session.student_name})
