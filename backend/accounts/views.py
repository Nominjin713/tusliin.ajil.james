from django.db import IntegrityError, transaction
from django.core.cache import cache
from hashlib import sha256
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json
import html

from .astronomy import lunar_month, natal_positions
from .models import Profile
from .serializers import (
    EmailTokenObtainPairSerializer,
    ProfileSerializer,
    RegisterSerializer,
)


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                user = serializer.save()
        except IntegrityError:
            return Response(
                {"email": ["Энэ и-мэйлээр бүртгэл үүссэн байна."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "email": user.email,
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
            status=status.HTTP_201_CREATED,
        )


class EmailTokenObtainPairView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer
    permission_classes = [AllowAny]


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = Profile.objects.filter(user=request.user).first()
        if profile is None:
            return Response(None, status=status.HTTP_200_OK)
        return Response(ProfileSerializer(profile).data)

    def put(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        serializer = ProfileSerializer(profile, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(is_complete=True)
        return Response(serializer.data)

    def patch(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class LunarCalendarView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        month_value = request.query_params.get("month", "")
        try:
            month_date = datetime.strptime(month_value, "%Y-%m").date()
        except ValueError:
            return Response(
                {"detail": "month must use YYYY-MM format."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(lunar_month(month_date.year, month_date.month))


class NatalChartView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        date_value = request.query_params.get("date", "")
        time_value = request.query_params.get("time")
        try:
            birth_date = datetime.strptime(date_value, "%Y-%m-%d").date()
            birth_time = (
                datetime.strptime(time_value, "%H:%M").time()
                if time_value
                else None
            )
        except ValueError:
            return Response(
                {"detail": "date must use YYYY-MM-DD and time must use HH:MM."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(natal_positions(birth_date, birth_time))


class DailyHoroscopeView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        sign = request.query_params.get("sign", "").strip().lower()
        allowed_signs = {
            "aries", "taurus", "gemini", "cancer", "leo", "virgo",
            "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces",
        }
        if sign not in allowed_signs:
            return Response(
                {"detail": "sign must be one of the 12 English zodiac names."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        url = "https://freehoroscopeapi.com/api/v1/get-horoscope/daily?" + urlencode({"sign": sign})
        try:
            request = Request(url, headers={"Accept": "application/json"})
            with urlopen(request, timeout=8) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, ValueError) as error:
            return Response(
                {"detail": f"Daily horoscope provider is unavailable: {error}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, dict) or not isinstance(data.get("horoscope"), str):
            return Response(
                {"detail": "Daily horoscope provider returned an invalid response."},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response({**data, "source": "FreeHoroscopeAPI"})


class TarotCardsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        providers = (
            ("FreeHoroscopeAPI", "https://freehoroscopeapi.com/api/v1/tarot/cards"),
            ("TarotAPI.dev", "https://tarotapi.dev/api/v1/cards"),
        )
        cards = None
        provider_name = ""
        provider_errors = []
        required_fields = {"name", "meaning_up", "meaning_rev", "desc"}
        for name, url in providers:
            try:
                upstream_request = Request(
                    url,
                    headers={
                        "Accept": "application/json",
                        "User-Agent": "TusulApp/1.0 (Tarot card data client)",
                    },
                )
                with urlopen(upstream_request, timeout=10) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                candidate = payload.get("cards") if isinstance(payload, dict) else None
                if candidate is None and isinstance(payload, list):
                    candidate = payload
                if (
                    isinstance(candidate, list)
                    and len(candidate) >= 78
                    and all(
                        isinstance(card, dict) and required_fields.issubset(card)
                        for card in candidate
                    )
                ):
                    cards = candidate
                    provider_name = name
                    break
                provider_errors.append(f"{name}: invalid tarot deck response")
            except (HTTPError, URLError, TimeoutError, ValueError) as error:
                provider_errors.append(f"{name}: {error}")
        if cards is None:
            return Response(
                {"detail": "Tarot providers are unavailable. " + "; ".join(provider_errors)},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response({"cards": cards, "source": provider_name})


class TarotTranslationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        text = request.data.get("text", "")
        if not isinstance(text, str) or not text.strip():
            return Response({"detail": "text is required."}, status=status.HTTP_400_BAD_REQUEST)
        if len(text.encode("utf-8")) > 500:
            return Response(
                {"detail": "Each translation must be 500 bytes or fewer."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cache_key = "tarot-mn-" + sha256(text.strip().encode("utf-8")).hexdigest()
        translated = cache.get(cache_key)
        if translated:
            return Response({"translated_text": translated, "source": "cache"})

        query = urlencode({"q": text.strip(), "langpair": "en|mn"})
        url = f"https://api.mymemory.translated.net/get?{query}"
        try:
            upstream_request = Request(
                url,
                headers={
                    "Accept": "application/json",
                    "User-Agent": "TusulApp/1.0 (Tarot reading translation)",
                },
            )
            with urlopen(upstream_request, timeout=10) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, ValueError) as error:
            return Response(
                {"detail": f"Mongolian translation service is unavailable: {error}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        response_data = payload.get("responseData", {}) if isinstance(payload, dict) else {}
        provider_status = payload.get("responseStatus") if isinstance(payload, dict) else None
        translated = response_data.get("translatedText") if isinstance(response_data, dict) else None
        if (
            not isinstance(translated, str)
            or not translated.strip()
            or translated.strip().casefold() == text.strip().casefold()
            or provider_status not in (200, "200")
        ):
            return Response(
                {"detail": "Translation service returned no Mongolian text."},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        translated = html.unescape(translated)
        cache.set(cache_key, translated, 60 * 60 * 24 * 30)
        return Response({"translated_text": translated, "source": "MyMemory"})
