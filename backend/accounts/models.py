from django.conf import settings
from django.db import models


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    gender = models.CharField(max_length=40, blank=True)
    name = models.CharField(max_length=120, blank=True)
    nickname = models.CharField(max_length=80, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    birth_time = models.TimeField(null=True, blank=True)
    birth_time_unknown = models.BooleanField(default=False)
    birth_place = models.CharField(max_length=160, blank=True)
    relationship_status = models.CharField(max_length=80, blank=True)
    partner_birth_date = models.DateField(null=True, blank=True)
    is_complete = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nickname or self.name or self.user.email
