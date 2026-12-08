import json
import secrets
from datetime import timedelta

import requests
from django.conf import settings
from django.contrib import messages as flash_messages
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.hashers import make_password, check_password
from django.core.mail import send_mail
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views import View
from django.views.decorators.http import require_POST
from django.utils.decorators import method_decorator

from .catalog import FREE_MODELS, PAID_MODELS, get_model
from .forms import RegistrationStartForm, LoginForm, VerifyCodeForm
from .models import Conversation, Message, EmailVerification

User = get_user_model()

def is_fa(request):
    return request.session.get("site_language", "en") == "fa"

def base_context(request):
    return {
        "language": request.session.get("site_language", "en"),
        "is_fa": is_fa(request),
        "free_models": FREE_MODELS,
        "paid_models": PAID_MODELS,
    }

def render_page(request, template, context=None, status=200):
    data = base_context(request)
    if context:
        data.update(context)
    return render(request, template, data, status=status)

def owner_conversations(request):
    if not request.user.is_authenticated:
        return Conversation.objects.none()
    return Conversation.objects.filter(user=request.user)

class LanguageView(View):
    def get(self, request, code):
        if code not in {"en", "fa"}:
            code = "en"
        request.session["site_language"] = code
        next_url = request.GET.get("next", "")
        if next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        return redirect("home")

class HomeView(View):
    def get(self, request):
        if request.user.is_authenticated:
            conversations = owner_conversations(request)
            active = conversations.first()
            if active:
                return redirect("conversation", pk=active.pk)
        return render_page(request, "chat/home.html", {"conversations": owner_conversations(request), "active": None})

class RegisterView(View):
    def get(self, request):
        if request.user.is_authenticated:
            return redirect("home")
        return render_page(request, "auth/register.html", {"form": RegistrationStartForm()})

    def post(self, request):
        if request.user.is_authenticated:
            return redirect("home")
        form = RegistrationStartForm(request.POST)
        if not form.is_valid():
            return render_page(request, "auth/register.html", {"form": form}, status=400)

        email = form.cleaned_data["email"]
        username = form.cleaned_data["username"]
        password_hash = make_password(form.cleaned_data["password1"])

        # Keep only the newest unverified code for this email.
        EmailVerification.objects.filter(email__iexact=email, is_used=False).delete()
        code = f"{secrets.randbelow(1_000_000):06d}"
        verification = EmailVerification.objects.create(
            email=email,
            username=username,
            password_hash=password_hash,
            code_hash=make_password(code),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        request.session["pending_verification_id"] = verification.pk

        try:
            send_mail(
                subject="Your Nexa verification code",
                message=f"Your Nexa verification code is {code}. It expires in 10 minutes. If you did not request it, you can ignore this email.",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=False,
            )
        except Exception:
            verification.delete()
            request.session.pop("pending_verification_id", None)
            form.add_error(None, "We could not send the verification email. Check your email settings and try again.")
            return render_page(request, "auth/register.html", {"form": form}, status=503)

        return redirect("verify_email")

class VerifyEmailView(View):
    def get(self, request):
        verification = self._pending(request)
        if not verification:
            return redirect("register")
        return render_page(request, "auth/verify.html", {"email": verification.email, "form": VerifyCodeForm()})

    def post(self, request):
        verification = self._pending(request)
        if not verification:
            return redirect("register")
        form = VerifyCodeForm(request.POST)
        if not form.is_valid():
            return render_page(request, "auth/verify.html", {"email": verification.email, "form": form}, status=400)
        if timezone.now() > verification.expires_at:
            verification.delete()
            request.session.pop("pending_verification_id", None)
            form.add_error("code", "This code has expired. Please register again.")
            return render_page(request, "auth/verify.html", {"email": "", "form": form}, status=400)
        if verification.attempts >= 5:
            verification.delete()
            request.session.pop("pending_verification_id", None)
            form.add_error("code", "Too many attempts. Please start registration again.")
            return render_page(request, "auth/verify.html", {"email": "", "form": form}, status=429)
        verification.attempts += 1
        verification.save(update_fields=["attempts"])
        if not check_password(form.cleaned_data["code"], verification.code_hash):
            form.add_error("code", "That code is not correct. Please try again.")
            return render_page(request, "auth/verify.html", {"email": verification.email, "form": form}, status=400)

        if User.objects.filter(username__iexact=verification.username).exists() or User.objects.filter(email__iexact=verification.email).exists():
            verification.delete()
            request.session.pop("pending_verification_id", None)
            form.add_error(None, "An account with those details already exists. Please sign in.")
            return render_page(request, "auth/verify.html", {"email": "", "form": form}, status=400)

        user = User.objects.create(username=verification.username, email=verification.email, password=verification.password_hash)
        verification.is_used = True
        verification.save(update_fields=["is_used"])
        verification.delete()
        request.session.pop("pending_verification_id", None)
        login(request, user)
        return redirect("home")

    @staticmethod
    def _pending(request):
        pk = request.session.get("pending_verification_id")
        if not pk:
            return None
        return EmailVerification.objects.filter(pk=pk, is_used=False).first()

class ResendCodeView(View):
    def post(self, request):
        pk = request.session.get("pending_verification_id")
        verification = EmailVerification.objects.filter(pk=pk, is_used=False).first() if pk else None
        if not verification:
            return redirect("register")
        if timezone.now() - verification.created_at < timedelta(seconds=60):
            flash_messages.warning(request, "Please wait a minute before requesting another code.")
            return redirect("verify_email")
        code = f"{secrets.randbelow(1_000_000):06d}"
        verification.code_hash = make_password(code)
        verification.created_at = timezone.now()
        verification.expires_at = timezone.now() + timedelta(minutes=10)
        verification.attempts = 0
        verification.save()
        try:
            send_mail("Your new Nexa verification code", f"Your new Nexa code is {code}. It expires in 10 minutes.", settings.DEFAULT_FROM_EMAIL, [verification.email], fail_silently=False)
        except Exception:
            flash_messages.error(request, "We could not send a new email. Check your email settings.")
        else:
            flash_messages.success(request, "A new code has been sent.")
        return redirect("verify_email")

class LoginView(View):
    def get(self, request):
        if request.user.is_authenticated:
            return redirect("home")
        return render_page(request, "auth/login.html", {"form": LoginForm()})

    def post(self, request):
        form = LoginForm(request.POST)
        username_or_email = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username_or_email, password=password)
        if user is None and "@" in username_or_email:
            found = User.objects.filter(email__iexact=username_or_email).first()
            if found:
                user = authenticate(request, username=found.username, password=password)
        if user is None:
            form.add_error(None, "Those details do not match an account.")
            return render_page(request, "auth/login.html", {"form": form}, status=400)
        login(request, user)
        return redirect("home")

class LogoutView(View):
    def post(self, request):
        logout(request)
        return redirect("home")

class NewConversationView(View):
    def get(self, request):
        if not request.user.is_authenticated:
            return redirect("login")
        model_id = request.GET.get("model", FREE_MODELS[0]["id"])
        model = get_model(model_id) or FREE_MODELS[0]
        conversation = Conversation.objects.create(user=request.user, model_id=model["id"], model_label=model["name"], title="New conversation")
        return redirect("conversation", pk=conversation.pk)

class ConversationView(View):
    def get(self, request, pk):
        if not request.user.is_authenticated:
            return redirect("login")
        active = get_object_or_404(Conversation, pk=pk, user=request.user)
        conversations = owner_conversations(request)
        return render_page(request, "chat/conversation.html", {
            "conversations": conversations,
            "active": active,
            "active_model": get_model(active.model_id),
            "chat_messages": active.messages.all(),
        })

class SendMessageView(View):
    def post(self, request, pk):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Please sign in first."}, status=401)
        conversation = get_object_or_404(Conversation, pk=pk, user=request.user)
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse({"error": "Invalid request body."}, status=400)
        message_text = str(payload.get("message", "")).strip()
        requested_model = str(payload.get("model_id", conversation.model_id))
        model = get_model(requested_model) or get_model(conversation.model_id)
        if not message_text:
            return JsonResponse({"error": "Write a message first."}, status=400)
        if len(message_text) > 12000:
            return JsonResponse({"error": "Message is too long."}, status=400)
        if not model:
            return JsonResponse({"error": "This model is not available."}, status=400)

        conversation.model_id = model["id"]
        conversation.model_label = model["name"]
        if not conversation.messages.exists() and conversation.title == "New conversation":
            conversation.title = message_text[:54].strip() or "New conversation"
        conversation.save()

        Message.objects.create(conversation=conversation, role="user", content=message_text)
        recent_messages = list(conversation.messages.order_by("-created_at").values("role", "content")[:21])
        history = list(reversed(recent_messages))
        try:
            answer = self._ask_provider(model, history)
        except Exception as exc:
            # Keep technical details out of the browser while preserving a useful server log.
            print(f"AI provider error ({model['id']}): {exc}")
            return JsonResponse({"error": "The model could not respond. Check the provider key, model access, and server terminal."}, status=502)
        Message.objects.create(conversation=conversation, role="assistant", content=answer)
        conversation.save(update_fields=["updated_at"])
        return JsonResponse({"reply": answer, "model": model["name"], "title": conversation.title})

    @staticmethod
    def _ask_provider(model, history):
        if model["id"].startswith("gemini:"):
            if not settings.GEMINI_API_KEY:
                raise RuntimeError("GEMINI_API_KEY is missing")
            model_name = model["id"].split(":", 1)[1]
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={settings.GEMINI_API_KEY}"
            contents = []
            for item in history:
                role = "user" if item["role"] == "user" else "model"
                contents.append({"role": role, "parts": [{"text": item["content"]}]})
            response = requests.post(url, json={"contents": contents}, timeout=75)
            if not response.ok:
                raise RuntimeError(f"Gemini HTTP {response.status_code}: {response.text[:500]}")
            data = response.json()
            try:
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
            except (KeyError, IndexError, TypeError):
                raise RuntimeError(f"Unexpected Gemini response: {data}")

        if not settings.OPENROUTER_API_KEY:
            raise RuntimeError("OPENROUTER_API_KEY is missing")
        model_name = model["id"].split(":", 1)[1]
        messages_payload = [{"role": item["role"], "content": item["content"]} for item in history]
        response = requests.post(
            f"{settings.OPENROUTER_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://127.0.0.1:8000",
                "X-Title": "Nexa Studio",
            },
            json={"model": model_name, "messages": messages_payload},
            timeout=75,
        )
        if not response.ok:
            raise RuntimeError(f"OpenRouter HTTP {response.status_code}: {response.text[:500]}")
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()

class RenameConversationView(View):
    def post(self, request, pk):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Sign in required."}, status=401)
        conversation = get_object_or_404(Conversation, pk=pk, user=request.user)
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse({"error": "Invalid request body."}, status=400)
        title = str(payload.get("title", "")).strip()
        if not title or len(title) > 180:
            return JsonResponse({"error": "Title must be between 1 and 180 characters."}, status=400)
        conversation.title = title
        conversation.save(update_fields=["title", "updated_at"])
        return JsonResponse({"ok": True, "title": title})

class DeleteConversationView(View):
    def post(self, request, pk):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Sign in required."}, status=401)
        conversation = get_object_or_404(Conversation, pk=pk, user=request.user)
        conversation.delete()
        return JsonResponse({"ok": True, "redirect": "/"})

class PlansView(View):
    def get(self, request):
        return render_page(request, "chat/plans.html")

class HistoryView(View):
    def get(self, request):
        if not request.user.is_authenticated:
            return redirect("login")
        conversations = owner_conversations(request)
        return render_page(request, "chat/history.html", {"conversations": conversations})
