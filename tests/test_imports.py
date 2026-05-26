import sys
import os

# Add root folder to python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set dummy environment variables to prevent setting errors during startup
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["JWT_SECRET_KEY"] = "e831fbb7d611894d812328ba3db56f05929b04870f7cf49f33cf2b694b2ab72a"

def test_imports():
    print("Beginning Automated Syntax & Import Verification...")
    try:
        from app.core.config import settings
        print("[OK] Core config imported successfully")
        
        from app.core.database import get_db, Base, engine, SessionLocal
        print("[OK] Core database imported successfully")
        
        from app.core.security import hash_password, verify_password, create_access_token, decode_access_token
        print("[OK] Core security utilities imported successfully")
        
        from app.models.user import User
        from app.models.url import URL
        print("[OK] Database models imported successfully")
        
        from app.schemas.auth import UserRegister, UserLogin, UserResponse, Token
        from app.schemas.url import URLCreate, URLResponse
        print("[OK] Pydantic schemas imported successfully")
        
        from app.routers.auth import router as auth_router
        from app.routers.urls import router as urls_router
        print("[OK] API routers imported successfully")
        
        from app.main import app
        print("[OK] FastAPI application entrypoint imported successfully")
        
        print("\n[SUCCESS] Syntax & Import Verification Passed Successfully!")
    except Exception as e:
        print(f"[ERROR] Verification failed due to error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    test_imports()
