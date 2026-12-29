# NetworkWhizz

- `frontend/`: Expo app (screens and UI). It talks only to the backend.
- `backend/`: FastAPI service (authentication, profile API, and later event discovery),
  plus the database scripts in `backend/supabase/`.

## Run it (two terminals)
Virtual Environment `.venv`:

```powershell
    python -m venv .venv  #setup virtual environment
    .venv\Scripts\activate #activates virtual environment
```

Backend, from `backend/`:

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m uvicorn app.main:app --reload
```

The first two commands are only needed once. Copy `.env.example` to `.env` and fill it in.
API docs are at http://localhost:8000/docs.

Frontend, from `frontend/`:

```powershell
npm install
npx expo start --web
```

To test on a phone, start the backend with `--host 0.0.0.0` and set `EXPO_PUBLIC_API_URL`
in `frontend/.env` to your computer's LAN IP. Use HTTPS anywhere beyond your own network,
because passwords are sent to the backend.

## Tests

```powershell
.venv\Scripts\python -m pytest
```

## City data

The city search uses [GeoNames](https://www.geonames.org) data (CC BY 4.0), processed by
`backend/scripts/build_places.py` into `backend/app/data/cities.tsv.gz`.
