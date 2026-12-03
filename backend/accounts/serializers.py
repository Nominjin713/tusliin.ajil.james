from django.contrib.auth import authenticate, get_user_model, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Profile

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120, trim_whitespace=True)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Энэ и-мэйлээр бүртгэл үүссэн байна.")
        return value

    def validate_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value

    def create(self, validated_data):
        email = validated_data["email"]
        user = User.objects.create_user(
            username=email, email=email, password=validated_data["password"]
        )
        Profile.objects.create(user=user, name=validated_data["name"])
        return user


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = "email"
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        email = attrs["email"].strip().lower()
        user = authenticate(
            request=self.context.get("request"),
            username=email,
            password=attrs["password"],
        )
        if user is None:
            raise serializers.ValidationError("И-мэйл эсвэл нууц үг буруу байна.")
        refresh = RefreshToken.for_user(user)
        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "email": user.email,
        }


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        exclude = ("user", "created_at", "updated_at")
        read_only_fields = ("is_complete",)
        extra_kwargs = {
            "gender": {"required": False, "allow_blank": True},
            "name": {"required": False, "allow_blank": True},
            "nickname": {"required": False, "allow_blank": True},
            "birth_date": {"required": False, "allow_null": True},
            "birth_time": {"required": False, "allow_null": True},
            "birth_place": {"required": False, "allow_blank": True},
            "relationship_status": {"required": False, "allow_blank": True},
            "partner_birth_date": {"required": False, "allow_null": True},
        }

    def validate(self, attrs):
        is_unknown = attrs.get(
            "birth_time_unknown",
            getattr(self.instance, "birth_time_unknown", False),
        )
        if is_unknown:
            attrs["birth_time"] = None
        return attrs
