# ไฟล์ accounts/views.py
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView
from courses.mixins import PageTitleMixin
from .forms import LoginForm, ProfileForm, SignUpForm
from .models import Profile

class LoginView(PageTitleMixin, auth_views.LoginView):
    form_class = LoginForm
    template_name = "accounts/form.html"
    page_title = "เข้าสู่ระบบ"
    redirect_authenticated_user = True

class SignUpView(
    PageTitleMixin, SuccessMessageMixin, CreateView
):
    form_class = SignUpForm
    template_name = "accounts/form.html"
    page_title = "สมัครสมาชิก"
    success_url = reverse_lazy("home")
    success_message = "ยินดีต้อนรับ %(first_name)s"

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        return response

class ProfileView(
    LoginRequiredMixin, PageTitleMixin,
    SuccessMessageMixin, UpdateView,
):
    form_class = ProfileForm
    template_name = "accounts/form.html"
    page_title = "บันทึกโปรไฟล์"
    success_url = reverse_lazy("accounts:profile")
    success_message = "บันทึกโปรไฟล์เรียบร้อยแล้ว"

    def get_object(self, queryset=None) -> Profile:
        profile, _ = Profile.objects.get_or_create(
            user=self.request.user
        )
        return profile
