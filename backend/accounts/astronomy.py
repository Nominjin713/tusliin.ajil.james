from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import astronomy


LOCAL_TIME_ZONE = ZoneInfo("Asia/Ulaanbaatar")
ZODIAC_SIGNS = (
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
)


def zodiac_sign(longitude: float) -> str:
    return ZODIAC_SIGNS[int(longitude % 360 // 30)]


def _utc_time(local_datetime: datetime) -> astronomy.Time:
    utc_datetime = local_datetime.astimezone(timezone.utc)
    seconds = utc_datetime.second + utc_datetime.microsecond / 1_000_000
    return astronomy.Time.Make(
        utc_datetime.year,
        utc_datetime.month,
        utc_datetime.day,
        utc_datetime.hour,
        utc_datetime.minute,
        seconds,
    )


def lunar_day(local_day: date) -> dict[str, object]:
    # Noon local time gives the phase and transit sign for the selected civil day.
    moment = _utc_time(datetime.combine(local_day, time(12), LOCAL_TIME_ZONE))
    phase_angle = astronomy.MoonPhase(moment)
    illumination = astronomy.Illumination(astronomy.Body.Moon, moment)
    moon_longitude = astronomy.EclipticGeoMoon(moment).lon
    waxing = phase_angle < 180

    if phase_angle < 7 or phase_angle >= 353:
        phase_name = "New moon"
    elif phase_angle < 83:
        phase_name = "Waxing crescent"
    elif phase_angle < 97:
        phase_name = "First quarter"
    elif phase_angle < 173:
        phase_name = "Waxing gibbous"
    elif phase_angle < 187:
        phase_name = "Full moon"
    elif phase_angle < 263:
        phase_name = "Waning gibbous"
    elif phase_angle < 277:
        phase_name = "Last quarter"
    else:
        phase_name = "Waning crescent"

    return {
        "date": local_day.isoformat(),
        "phase_angle": round(phase_angle, 3),
        "phase_name": phase_name,
        "illumination": round(illumination.phase_fraction, 4),
        "waxing": waxing,
        "moon_longitude": round(moon_longitude, 3),
        "moon_sign": zodiac_sign(moon_longitude),
        "time_zone": "Asia/Ulaanbaatar",
    }


def lunar_month(year: int, month: int) -> dict[str, object]:
    first_day = date(year, month, 1)
    sunday_offset = (first_day.weekday() + 1) % 7
    grid_start = first_day - timedelta(days=sunday_offset)
    days = [lunar_day(grid_start + timedelta(days=index)) for index in range(42)]
    return {"month": f"{year:04d}-{month:02d}", "days": days}


def natal_positions(birth_date: date, birth_time: time | None) -> dict[str, object]:
    has_exact_time = birth_time is not None
    local_birth = datetime.combine(
        birth_date,
        birth_time or time(12),
        LOCAL_TIME_ZONE,
    )
    moment = _utc_time(local_birth)
    sun_longitude = astronomy.SunPosition(moment).elon % 360
    moon_longitude = astronomy.EclipticGeoMoon(moment).lon % 360
    return {
        "birth_datetime_local": local_birth.isoformat(),
        "time_zone": "Asia/Ulaanbaatar",
        "sun_sign": zodiac_sign(sun_longitude),
        "sun_longitude": round(sun_longitude, 3),
        "moon_sign": zodiac_sign(moon_longitude),
        "moon_longitude": round(moon_longitude, 3),
        "moon_sign_is_approximate": not has_exact_time,
        "rising_sign": None,
        "rising_sign_requires_coordinates": True,
    }
