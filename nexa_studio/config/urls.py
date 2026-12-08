from django.contrib import admin
from django.urls import path
from chat import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.HomeView.as_view(), name="home"),
    path("language/<str:code>/", views.LanguageView.as_view(), name="set_language"),
    path("register/", views.RegisterView.as_view(), name="register"),
    path("register/verify/", views.VerifyEmailView.as_view(), name="verify_email"),
    path("register/resend/", views.ResendCodeView.as_view(), name="resend_code"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("chat/new/", views.NewConversationView.as_view(), name="new_conversation"),
    path("chat/<int:pk>/", views.ConversationView.as_view(), name="conversation"),
    path("chat/<int:pk>/send/", views.SendMessageView.as_view(), name="send_message"),
    path("chat/<int:pk>/rename/", views.RenameConversationView.as_view(), name="rename_conversation"),
    path("chat/<int:pk>/delete/", views.DeleteConversationView.as_view(), name="delete_conversation"),
    path("plans/", views.PlansView.as_view(), name="plans"),
    path("history/", views.HistoryView.as_view(), name="history"),
]
