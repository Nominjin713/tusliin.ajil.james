from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenRefreshView

from accounts.views import (
    EmailTokenObtainPairView,
    LunarCalendarView,
    NatalChartView,
    RegisterView,
    DailyHoroscopeView,
    TarotCardsView,
    TarotTranslationView,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/register/", RegisterView.as_view(), name="register"),
    path("api/auth/token/", EmailTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/astronomy/lunar-calendar/", LunarCalendarView.as_view(), name="lunar_calendar"),
    path("api/astronomy/natal-chart/", NatalChartView.as_view(), name="natal_chart"),
    path("api/astrology/daily-horoscope/", DailyHoroscopeView.as_view(), name="daily_horoscope"),
    path("api/tarot/cards/", TarotCardsView.as_view(), name="tarot_cards"),
    path("api/tarot/translate/", TarotTranslationView.as_view(), name="tarot_translate"),
    path("api/", include("accounts.urls")),
]
