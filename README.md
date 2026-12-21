# DreamLive

DreamLive is a Django REST API for user accounts and profile management. It uses JWT authentication, password-reset emails, SQLite for local storage, and Django Channels with Redis.

## Features

- Custom user model with full name, username, email, and phone fields
- Registration and JWT login
- Access-token refresh
- Forgot-password and reset-password flows
- Authenticated profile retrieval and updates
- Paginated active-user profile listing
- Profile gender, date of birth, picture, bio, interests, and Instagram handle
- Django admin interface

## Tech Stack

- Python
- Django 5.2
- Django REST Framework
- Simple JWT
- django-filter
- django-cors-headers
- Django Channels
- Redis
- SQLite

## Project Structure

```text
DreamLive/
├── apps/
│   ├── accounts/       # Custom user model, authentication, and password reset
│   └── profiles/       # User profile model and profile APIs
├── config/             # Django project settings and root routes
├── profile_pictures/   # Uploaded profile picture files
├── db.sqlite3          # Local SQLite database
├── manage.py
└── requirements.txt
```

## Requirements

- Python 3.10 or newer
- Redis
- A SMTP email account for password-reset emails

## Local Setup

### 1. Clone the repository

```powershell
git clone <repository-url>
cd DreamLive
```

### 2. Create and activate a virtual environment

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, allow scripts for the current session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```dotenv
REDIS_URL=redis://127.0.0.1:6379
EMAIL_HOST_USER=your-email@example.com
EMAIL_HOST_PASSWORD=your-email-app-password
FRONTEND_URL=http://localhost:3000
```

Start Redis locally before running the application.

### 5. Apply database migrations

```powershell
python manage.py migrate
```

### 6. Create an admin user

```powershell
python manage.py createsuperuser
```

### 7. Start the development server

```powershell
python manage.py runserver
```

The API is available at `http://127.0.0.1:8000/`, and the Django admin is at `http://127.0.0.1:8000/admin/`.

## API Endpoints

### Account endpoints

| Method | Endpoint | Authentication | Description |
|---|---|---|---|
| `POST` | `/api/accounts/register/` | None | Register a user |
| `POST` | `/api/accounts/login/` | None | Obtain JWT access and refresh tokens |
| `POST` | `/api/accounts/token/refresh/` | None | Refresh an access token |
| `POST` | `/api/accounts/forgot-password/` | None | Request a password-reset email |
| `POST` | `/api/accounts/reset-password/` | None | Reset a password using reset details |

### Profile endpoints

| Method | Endpoint | Authentication | Description |
|---|---|---|---|
| `GET` | `/api/profile/` | Bearer JWT | Get the current user's profile |
| `PUT` | `/api/profile/` | Bearer JWT | Fully update the current user's profile |
| `PATCH` | `/api/profile/` | Bearer JWT | Partially update the current user's profile |
| `GET` | `/api/users/` | Bearer JWT | List active user profiles |

Send authenticated requests using the JWT access token:

```http
Authorization: Bearer <access-token>
```

Profile endpoints support JSON and multipart profile-picture uploads.

## Testing

Run the Django test suite with:

```powershell
python manage.py test
```

## Development Notes

- The database is SQLite (`db.sqlite3`) by default.
- `DEBUG` is enabled in the current development settings.
- Password-reset emails use Gmail SMTP over SSL on port `465`.
- JWT access tokens expire after 30 minutes, and refresh tokens expire after 7 days.
- API pagination is limited to 20 items per page, with a maximum page size of 100 for profile listings.
- Replace development secrets and SMTP credentials before deploying.
