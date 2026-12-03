from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "name", "nickname", "birth_date", "updated_at")
    search_fields = ("user__email", "name", "nickname")
