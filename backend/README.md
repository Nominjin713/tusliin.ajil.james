# ASTRA backend

Django REST Framework API backed by PostgreSQL. The Flutter app uses the endpoints below.

## Local setup (Windows PowerShell)

1. Install Python 3.10+ and Docker Desktop.
2. In this directory, copy `.env.example` to `.env` and set a private `DJANGO_SECRET_KEY` and database password.
3. Start PostgreSQL: `docker compose up -d db`
4. Create a virtual environment and install the backend packages:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

5. Load the variables in `.env` into the current PowerShell session, then initialize and start Django:

   ```powershell
   Get-Content .env | ForEach-Object {
     if ($_ -match '^([^#=]+)=(.*)$') { [Environment]::SetEnvironmentVariable($matches[1], $matches[2], 'Process') }
   }
   py manage.py migrate
   py manage.py runserver 0.0.0.0:8000
   ```

The Flutter app defaults to the development computer's LAN address `192.168.1.12`, so a phone on the same Wi-Fi can reach the API. Update this address in `lib/services/api_client.dart` if the computer's IP changes. For an Android emulator, override it with `--dart-define=API_BASE_URL=http://10.0.2.2:8000/api`. For local desktop use, set `--dart-define=API_BASE_URL=http://127.0.0.1:8000/api`. Allow inbound connections to ports 8000 and 8080 through the development computer's firewall.

## API

- `POST /api/auth/register/` — `{ "email": "...", "password": "..." }`; creates an account and returns JWT access and refresh tokens.
- `POST /api/auth/token/` — email/password login; returns access and refresh tokens.
- `POST /api/auth/token/refresh/` — refresh an access token.
- `GET /api/profile/` — returns the signed-in user's profile, or JSON `null` until onboarding is saved.
- `PUT /api/profile/` — create or replace the signed-in user's profile.
- `PATCH /api/profile/` — update selected profile fields.

`GET /api/astronomy/lunar-calendar/?month=YYYY-MM` returns the 42 calendar cells around a month with calculated Moon phase, illumination, and tropical Moon sign for noon in Ulaanbaatar.

`GET /api/astronomy/natal-chart/?date=YYYY-MM-DD&time=HH:MM` calculates tropical Sun and Moon signs for local Ulaanbaatar birth time. Omit `time` to use local noon and mark the Moon sign approximate. Rising sign is not returned without birth coordinates.

`GET /api/astrology/daily-horoscope/?sign=aries` proxies the current daily Sun-sign reading from [FreeHoroscopeAPI](https://freehoroscopeapi.com/docs). This public endpoint needs no API key. Horoscope text is entertainment/reflection content, not a factual forecast.

`GET /api/tarot/cards/` loads the full 78-card deck with upright/reversed meanings from FreeHoroscopeAPI, and falls back to [TarotAPI.dev](https://github.com/ekelen/tarot-api) if that provider is unavailable. The app lets the user select two or three cards and displays those API meanings. When FreeHoroscopeAPI supplies the deck, its required attribution is shown in the Tarot screen. Card illustrations are loaded from the [sixseeds/tarot-api GitHub Pages image endpoint](https://petaloverflow.github.io/tarot-api/); its [README](https://github.com/sixseeds/tarot-api) identifies the Rider-Waite images as public domain. Tarot is presented for reflection and entertainment.

`POST /api/tarot/translate/` translates each selected English card meaning to Mongolian through [MyMemory](https://mymemory.translated.net/doc/spec.php). MyMemory's anonymous quota is 5,000 characters per day; successful translations are cached by the backend for 30 days. If translation is unavailable, the Tarot screen labels and shows the English source text.

Astronomical positions are calculated by the MIT-licensed Astronomy Engine package. The Moon phase is shared for a given date; birth-chart positions use the supplied birth date and time. Daily horoscope text comes from FreeHoroscopeAPI. Mood prompts and compatibility interpretations are app-authored astrology content, not scientific predictions.

Each profile endpoint is scoped to the authenticated user. Never use the local `.env` values in production.
