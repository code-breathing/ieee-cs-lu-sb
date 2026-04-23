# Alumni Voting System

A secure web-based voting system for IEEE alumni elections.

## Features
- Email OTP login (no password required)
- Alumni ID verification
- Profile card confirmation
- Single vote per email enforcement
- Live vote count results

## Tech Stack
- Backend: Django (Python)
- Database: SQLite (dev) / PostgreSQL (production)
- Email: SendGrid
- Hosting: Render (planned)

## Demo Flow
1. Visit `/accounts/login/` → enter email
2. Check terminal for OTP code → verify
3. Enter Alumni ID (e.g. `20261234`) + Committee Year
4. Confirm profile card
5. Cast vote (one per position)
6. View live results at `/results/`

## Local Setup
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```