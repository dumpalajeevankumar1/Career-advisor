from django.contrib import admin
from .models import (
    Student,
    UserProfile,
    QuizQuestion,
    QuizResult,
    SkillsInterests,
    ChatSession,
    ChatMessage
)

# Register models
admin.site.register(Student)
admin.site.register(UserProfile)
admin.site.register(QuizQuestion)
admin.site.register(QuizResult)
admin.site.register(SkillsInterests)
admin.site.register(ChatSession)
admin.site.register(ChatMessage)
