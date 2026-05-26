# FastAPI & AWS RDS URL Shortener API

A modern, highly performant, production-ready URL Shortener API built using **Python 3.11+**, **FastAPI**, and **SQLAlchemy** (fully compatible with **SQLite** for local development and **AWS RDS PostgreSQL** for cloud deployment). It features custom secure JWT-based authentication, unique 6-character alphanumeric short codes, real-time redirection, click-count tracking, and custom global error handling with Pydantic v2 schemas.

---

## Features

- 🔐 **Custom Authentication**: User registration and login using hashed passwords with `passlib` and `bcrypt` plus custom JWT tokens.
- 🔗 **URL Shortening**: Generates extremely random, unique 6-character alphanumeric keys for original destination links.
- ⚡ **Redirection**: Real-time HTTP 307 redirection from short links (`GET /{short_code}`) directly to original long URLs.
- 📊 **Analytics**: Automatically records and increments click counts for every redirection request.
- 📂 **URL Management**: Fully-secured endpoints to list all URLs created by the currently authenticated user and delete specific URLs owned by them.
- 🛡️ **Robust Validation**: Powered by strict Pydantic v2 data models for input and output.
- ⚙️ **Production Error Handling**: Built-in global exception middleware providing structured error messages for validation failures, missing records, and unexpected server bugs.
- 🗄️ **Database Auto-Initialization**: Automatically initializes and builds the database schema on application startup—no manual SQL script executions needed!

---

## Tech Stack

- **Language**: Python 3.11+
- **Web Framework**: FastAPI
- **Database Engine**: SQLAlchemy ORM (SQLite / PostgreSQL)
- **Validation**: Pydantic v2
- **Security**: python-jose (JWT), passlib (bcrypt)
- **Server**: Uvicorn

---

## Setup & Installation Instructions

Refer to the complete, step-by-step **[SETUP_GUIDE.md](SETUP_GUIDE.md)** for exhaustive details on running the application locally and deploying it using AWS App Runner, Elastic Beanstalk, or EC2.

### 1. Install Dependencies
Initialize a virtual environment and install the required modules:
```bash
# Create a virtual environment
python -m venv venv

# Activate virtual environment (Windows Powershell)
.\venv\Scripts\Activate.ps1
# (Linux/macOS)
source venv/bin/activate

# Install all requirements
pip install -r requirements.txt
```

### 2. Environment Configuration
Copy the sample environment file to create your active `.env` config file:
```bash
cp .env.example .env
```
By default, the `.env` file is pre-configured to use a local **SQLite** database file (`sqlite:///./shortener.db`), enabling immediate running without any external database setup!

### 3. Running the Development Server
Launch the local development web server:
```bash
uvicorn app.main:app --reload
```
The database and tables will be automatically created, and the API is now running locally!
- **Base URL**: `http://localhost:8000`
- **Interactive API Docs (Swagger UI)**: `http://localhost:8000/docs`

---

## API Endpoints Reference

| Method | Endpoint | Auth Required | Request Body | Description | Success Response (HTTP) |
|:---|:---|:---:|:---|:---|:---|
| **GET** | `/` | ❌ No | None | Base API status check. | `200 OK` (JSON API info) |
| **POST** | `/api/auth/register` | ❌ No | `{"email": "...", "password": "..."}` | Register a new user profile with email and password (minimum 6 characters). | `201 Created` (User data details) |
| **POST** | `/api/auth/login` | ❌ No | `{"email": "...", "password": "..."}` | Authenticate user and obtain a JWT bearer token. | `200 OK` (Access JWT token) |
| **POST** | `/api/urls` | 🔑 Yes | `{"original_url": "..."}` | Shorten a long URL under the active authenticated user's profile. | `201 Created` (URL record + short URL link) |
| **GET** | `/api/urls` | 🔑 Yes | None | List all URLs created by the currently authenticated user. | `200 OK` (Array of user URLs) |
| **DELETE** | `/api/urls/{short_code}` | 🔑 Yes | None | Delete a shortened URL by its short code (ownership enforced). | `200 OK` (Deletion success confirmation) |
| **GET** | `/{short_code}` | ❌ No | None | Redirect path. Redirects to original long URL with standard HTTP 307. Increments click count. | `307 Temporary Redirect` |
