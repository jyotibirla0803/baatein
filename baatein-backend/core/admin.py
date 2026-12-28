from django import forms
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from . import services
from .models import User, Entry, Session, Report, Withdrawal, Payment

HOST_ONLY = {"voice", "verified", "age_confirmed", "age_confirmed_by", "age_confirmed_at"}

class UserForm(forms.ModelForm):
    add_balance = forms.IntegerField(label="Add balance (₹)", required=False, min_value=1, max_value=10000,
        help_text="For testing or goodwill. Recorded in the caller’s history.")

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    form = UserForm

    def get_fields(self, request, obj=None):
        fields = list(self.fields)
        if obj and obj.role == "caller":  # callers need no approval
            fields = [f for f in fields if f not in HOST_ONLY]
            if request.user.is_superuser:
                fields.append("add_balance")
        return fields

    @admin.display(description="Approval")
    def approval(self, user):
        if user.role == "caller":
            return "Auto verified"
        return "Approved" if user.verified and user.age_confirmed else "Pending"

    list_display = ["phone", "name", "role", "approval", "online", "balance", "is_active"]
    list_filter = ["role", "verified", "is_active"]
    fields = ["phone", "name", "role", "language", "dob", "avatar", "city", "bio", "category", "voice", "verified", "age_confirmed", "age_confirmed_by", "age_confirmed_at", "is_active", "balance"]
    readonly_fields = ["balance", "voice", "age_confirmed_by", "age_confirmed_at"]
    actions = ["reject_voice"]

    def save_model(self, request, obj, form, change):
        if "age_confirmed" in form.changed_data:  # keep a record of who confirmed
            obj.age_confirmed_by = request.user.get_username() if obj.age_confirmed else ""
            obj.age_confirmed_at = timezone.now() if obj.age_confirmed else None
            if not obj.age_confirmed:
                obj.online = False
        super().save_model(request, obj, form, change)
        amount = form.cleaned_data.get("add_balance")
        if amount and request.user.is_superuser and obj.role == "caller":
            services.move(obj, amount, "top-up by admin")

    @admin.display(description="Voice clip")
    def voice(self, user):
        if not user.voice_clip:
            return "None"
        return format_html('<a href="{}">Listen</a>', reverse("admin:voice", args=[user.pk]))

    @admin.action(description="Reject voice clip")
    def reject_voice(self, request, queryset):
        for user in queryset.exclude(voice_clip=""):
            user.voice_clip.delete(save=False)
            User.objects.filter(pk=user.pk).update(voice_clip="", verified=False, online=False)

    def get_urls(self):
        return [path("<int:pk>/voice/", self.admin_site.admin_view(self.play), name="voice")] + super().get_urls()

    def play(self, request, pk):
        user = User.objects.filter(pk=pk).first()
        if not self.has_view_permission(request):
            raise PermissionDenied
        if not user or not user.voice_clip:
            raise Http404
        return FileResponse(user.voice_clip.open("rb"), content_type="audio/mp4")

admin.site.register([Entry, Session, Payment])

@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ["at", "about", "by", "reason", "resolved"]
    list_filter = ["resolved"]
    actions = ["suspend_reported", "mark_resolved"]

    @admin.action(description="Suspend reported user", permissions=["change"])
    def suspend_reported(self, request, queryset):
        for report in queryset:
            services.suspend(report.about)
        queryset.update(resolved=True)

    @admin.action(description="Mark resolved", permissions=["change"])
    def mark_resolved(self, request, queryset):
        queryset.update(resolved=True)

@admin.register(Withdrawal)
class WithdrawalAdmin(admin.ModelAdmin):
    list_display = ["at", "user", "amount", "upi", "paid"]
    list_filter = ["paid"]
    readonly_fields = ["user", "amount", "upi"]
