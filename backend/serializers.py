# backend/serializers.py

from rest_framework import serializers
from .models import (
    Student, 
    QuizResult, 
    SkillsInterests, 
    UserProfile, 
    ChatSession, 
    ChatMessage,
    CollegePredictionSession,
    CollegePredictionMessage,
    LearningPathSession,
    LearningPathMessage
)
from django.contrib.auth.models import User

# ======================================
# USER / STUDENT SERIALIZERS
# ======================================

class UserSerializer(serializers.ModelSerializer):
    """Serialize basic Django User details."""
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']


class StudentSerializer(serializers.ModelSerializer):
    """Serialize Student model, including related User."""
    user = UserSerializer(read_only=True)

    class Meta:
        model = Student
        fields = ['id', 'user', 'grade', 'interests', 'profile_completed']


class UserProfileSerializer(serializers.ModelSerializer):
    """Serialize additional user profile info."""
    user = UserSerializer(read_only=True)

    class Meta:
        model = UserProfile
        fields = ['id', 'user', 'age', 'study', 'interests', 'goal', 'project', 'created_at']


# ======================================
# QUIZ & SKILLS SERIALIZERS
# ======================================

class QuizResultSerializer(serializers.ModelSerializer):
    """Serialize quiz results for a user."""
    user_profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = QuizResult
        fields = ['id', 'user_profile', 'answers', 'recommended_field', 'score', 'grade', 'created_at']


class SkillsInterestsSerializer(serializers.ModelSerializer):
    """Serialize student skills and interests."""
    student = StudentSerializer(read_only=True)

    class Meta:
        model = SkillsInterests
        fields = ['id', 'student', 'skills', 'interests']


# ======================================
# CHATBOT / MESSAGES SERIALIZERS
# ======================================

class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = ['id', 'session', 'sender', 'text', 'created_at']


class ChatSessionSerializer(serializers.ModelSerializer):
    messages = ChatMessageSerializer(many=True, read_only=True)

    class Meta:
        model = ChatSession
        fields = ['id', 'title', 'created_at', 'messages']


# ======================================
# COLLEGE PREDICTION SERIALIZERS
# ======================================

class CollegePredictionMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = CollegePredictionMessage
        fields = ['id', 'session', 'sender', 'text', 'created_at']


class CollegePredictionSessionSerializer(serializers.ModelSerializer):
    messages = CollegePredictionMessageSerializer(many=True, read_only=True)

    class Meta:
        model = CollegePredictionSession
        fields = ['id', 'title', 'created_at', 'messages']


# ======================================
# LEARNING PATH SERIALIZERS
# ======================================

class LearningPathMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = LearningPathMessage
        fields = ['id', 'session', 'sender', 'text', 'created_at']


class LearningPathSessionSerializer(serializers.ModelSerializer):
    messages = LearningPathMessageSerializer(many=True, read_only=True)

    class Meta:
        model = LearningPathSession
        fields = ['id', 'student_name', 'created_at', 'messages']
