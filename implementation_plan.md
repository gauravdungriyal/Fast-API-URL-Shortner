# Implementation Plan - Refactoring to SQLAlchemy (Fully AWS Compatible)

This plan outlines the refactoring of our FastAPI URL Shortener from using the Supabase-specific client library to standard **SQLAlchemy**. This migration makes the codebase compatible with **SQLite** (for seamless offline local development) and **AWS RDS / PostgreSQL** (for native cloud deployment) with zero code modifications between environments.

---

## User Review Required

> [!IMPORTANT]
> **Key Architectural Upgrades:**
> 1. **Codebase Independence:** We are removing the `supabase` client dependency entirely. The app will communicate with standard databases using SQL.
> 2. **Environment Variable Changes:** The environment variables `SUPABASE_URL` and `SUPABASE_KEY` will be replaced with a single standard `DATABASE_URL` connection string.
> 3. **Auto-Table Creation:** We will configure the application to automatically create tables in the database (SQLite or PostgreSQL) on startup. You no longer need to copy/paste SQL scripts manually.

---

## Proposed Changes

### 1. Dependencies and Config

#### [MODIFY] [requirements.txt](file:///d:/Fast-API-URL-Shortner/requirements.txt)
* Remove `supabase>=2.4.0` from the packages list.
* Add `sqlalchemy>=2.0.0` and `psycopg2-binary>=2.9.0` (standard PostgreSQL adapter for Python).

#### [MODIFY] [config.py](file:///d:/Fast-API-URL-Shortner/app/core/config.py)
* Remove settings for `SUPABASE_URL` and `SUPABASE_KEY`.
* Add `DATABASE_URL` setting with a default fallback of `sqlite:///./shortener.db` for local execution.

#### [MODIFY] [.env.example](file:///d:/Fast-API-URL-Shortner/.env.example) and [.env](file:///d:/Fast-API-URL-Shortner/.env)
* Update parameters to match the new `DATABASE_URL` structure.

---

### 2. Database Connection and ORM Models

#### [MODIFY] [database.py](file:///d:/Fast-API-URL-Shortner/app/core/database.py)
* Replace Supabase client instantiation with a standard SQLAlchemy engine and session factory (`SessionLocal`).
* Ensure that for SQLite connections, `connect_args={"check_same_thread": False}` is passed.
* Implement standard `get_db()` session lifecycle dependency (`yield db` / `db.close()`).
* Define the declarative `Base` class.

#### [MODIFY] [user.py](file:///d:/Fast-API-URL-Shortner/app/models/user.py)
* Convert the `User` model from a Pydantic BaseModel to a **SQLAlchemy Declarative Model** mapping to the `users` table.
* Attributes:
  * `id`: `UUID(as_uuid=True)`, Primary Key, default `uuid.uuid4`.
  * `email`: `String(255)`, unique, indexed, non-nullable.
  * `hashed_password`: `String`, non-nullable.
  * `created_at`: `DateTime`, non-nullable, default `datetime.utcnow`.

#### [MODIFY] [url.py](file:///d:/Fast-API-URL-Shortner/app/models/url.py)
* Convert the `URL` model from a Pydantic BaseModel to a **SQLAlchemy Declarative Model** mapping to the `urls` table.
* Attributes:
  * `id`: `UUID(as_uuid=True)`, Primary Key, default `uuid.uuid4`.
  * `original_url`: `String`, non-nullable.
  * `short_code`: `String(10)`, unique, indexed, non-nullable.
  * `click_count`: `Integer`, non-nullable, default `0`.
  * `created_at`: `DateTime`, non-nullable, default `datetime.utcnow`.
  * `owner_id`: `UUID`, ForeignKey referencing `users.id` with `ondelete="CASCADE"`.

---

### 3. API Routers Refactoring

#### [MODIFY] [auth.py](file:///d:/Fast-API-URL-Shortner/app/routers/auth.py)
* Replace dependencies typing: change `db: Client` (Supabase) to `db: Session` (SQLAlchemy).
* Refactor `get_current_user`, `register`, and `login` query functions:
  * e.g., Replace `db.table("users").select("*").eq("email", email).execute()` with `db.query(User).filter(User.email == email).first()`.
  * e.g., Replace `.insert(...)` with standard `db.add(new_user); db.commit(); db.refresh(new_user)`.

#### [MODIFY] [urls.py](file:///d:/Fast-API-URL-Shortner/app/routers/urls.py)
* Replace dependencies typing: `db: Session = Depends(get_db)`.
* Refactor URL shortening, listing, checking, and deleting:
  * e.g., `db.query(URL).filter(URL.short_code == code).first()`.
  * e.g., Deletion: `db.delete(url_record); db.commit()`.

---

### 4. Entrypoint and Guides

#### [MODIFY] [main.py](file:///d:/Fast-API-URL-Shortner/app/main.py)
* Import `Base` and `engine` from `app.core.database`.
* Call `Base.metadata.create_all(bind=engine)` inside startup to automatically initialize tables.
* Refactor the root level GET `/{short_code}` redirect handler to use SQLAlchemy queries and session updates to increment click counts.

#### [MODIFY] [test_imports.py](file:///d:/Fast-API-URL-Shortner/tests/test_imports.py)
* Adjust env variables set for tests to include a dummy `DATABASE_URL=sqlite:///./test.db` instead of the old Supabase variables.

#### [MODIFY] [SETUP_GUIDE.md](file:///d:/Fast-API-URL-Shortner/SETUP_GUIDE.md)
* Rewrite setup instructions to omit the manual Supabase SQL editor step and replace it with step-by-step instructions for provisioning an **AWS RDS PostgreSQL** instance, creating security groups, and specifying the connection string.

---

## Verification Plan

### Automated Tests
* Run `python tests/test_imports.py` to ensure all imports, models, and schemas compile cleanly under SQLAlchemy.
* Execute a test migration locally using SQLite to verify all tables build automatically.

### Manual Verification
* Start the local server: `uvicorn app.main:app --reload`
* Open `http://127.0.0.1:8000/docs`.
* Perform full validation loop:
  1. Register a new user (`/api/auth/register`).
  2. Log in and get the bearer token (`/api/auth/login`).
  3. Shorten a URL (`/api/urls`).
  4. Access the short redirection link and verify that click count increases in database.
  5. List user's URLs (`/api/urls`).
  6. Delete the URL and verify it no longer exists.
