from django.contrib import admin
from .models import Conversation, Message, EmailVerification

class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ("role", "content", "created_at")

@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "model_label", "updated_at")
    search_fields = ("title", "user__username", "user__email")
    inlines = [MessageInline]

@admin.register(EmailVerification)
class EmailVerificationAdmin(admin.ModelAdmin):
    list_display = ("email", "username", "created_at", "expires_at", "is_used", "attempts")
    readonly_fields = ("email", "username", "password_hash", "code_hash", "created_at", "expires_at", "attempts", "is_used")
