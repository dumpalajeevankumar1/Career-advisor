from django.db import models
from django.contrib.auth.models import User

# ======================================
# STUDENT PROFILE
# ======================================

class Student(models.Model):
    """
    Extends the default Django User model with student-specific details.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    grade = models.IntegerField()
    interests = models.TextField(blank=True)
    profile_completed = models.BooleanField(default=False)

    def __str__(self):
        return self.user.username


class UserProfile(models.Model):
    """
    Stores additional user information for quizzes, goals, and chatbot personalization.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    age = models.CharField(max_length=10, blank=True, null=True)
    study = models.CharField(max_length=100, blank=True, null=True)
    interests = models.TextField(blank=True, null=True)
    goal = models.CharField(max_length=200, blank=True, null=True)
    project = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Profile {self.id} - {self.study or 'N/A'}"


# ======================================
# QUIZ
# ======================================

class QuizQuestion(models.Model):
    """
    Represents a quiz question with multiple-choice options linked to career fields.
    """
    question_text = models.TextField()
    options = models.JSONField()  # Example: ["AI", "Cybersecurity", "Data Science"]
    fields = models.JSONField()   # Example: ["Artificial Intelligence", "Cybersecurity", "Data Science"]

    def __str__(self):
        return self.question_text[:50]


class QuizResult(models.Model):
    """
    Stores the result of a student's quiz along with score and recommended career field.
    """
    user_profile = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name="quiz_results")
    answers = models.JSONField()  # Example: {"Q1": "AI", "Q2": "Cybersecurity"}
    recommended_field = models.CharField(max_length=200)
    score = models.IntegerField(default=0)
    grade = models.CharField(max_length=2, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"QuizResult for User {self.user_profile.id} - {self.recommended_field}"


# ======================================
# STUDENT SKILLS & INTERESTS
# ======================================

class SkillsInterests(models.Model):
    """
    Stores students' declared skills and interests for personalized recommendations.
    """
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="skills_interests")
    skills = models.TextField(blank=True)
    interests = models.TextField(blank=True)

    def __str__(self):
        return f"Skills/Interests of {self.student.user.username}"


# ======================================
# CHATBOT MEMORY (Career Advisor / ChatGPT-style)
# ======================================

class ChatSession(models.Model):
    """
    Represents a conversation session between a user and the AI.
    """
    title = models.CharField(max_length=255, default="New Chat")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class ChatMessage(models.Model):
    """
    Stores messages exchanged in a ChatSession.
    """
    session = models.ForeignKey(ChatSession, related_name="messages", on_delete=models.CASCADE)
    sender = models.CharField(max_length=10, choices=[("user","User"),("bot","Bot")])
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender.capitalize()}: {self.text[:40]}"


# ======================================
# COLLEGE COMPASS
# ======================================

class CollegePredictionSession(models.Model):
    """Stores College Compass prediction sessions."""
    title = models.CharField(max_length=255, default="College Compass Session")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class CollegePredictionMessage(models.Model):
    """Stores messages exchanged in College Compass sessions."""
    session = models.ForeignKey(CollegePredictionSession, related_name="messages", on_delete=models.CASCADE)
    sender = models.CharField(max_length=10, choices=[("user","User"),("bot","Bot")])
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender}: {self.text[:50]}"


# ======================================
# SCHOOL LEARNING PATH
# ======================================

class LearningPathSession(models.Model):
    """Represents a learning path session for a student."""
    student_name = models.CharField(max_length=255, default="Student")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student_name} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"


class LearningPathMessage(models.Model):
    """Stores messages/suggestions from the AI for a LearningPathSession."""
    session = models.ForeignKey(LearningPathSession, related_name="messages", on_delete=models.CASCADE)
    sender = models.CharField(max_length=10, choices=[("user","User"),("bot","Bot")])
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender}: {self.text[:50]}"
