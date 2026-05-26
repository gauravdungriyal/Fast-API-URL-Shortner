from fastapi import FastAPI, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db, Base, engine
from app.routers import auth, urls
from app.models.url import URL

# Automatically create all tables on application startup
Base.metadata.create_all(bind=engine)

# Initialize FastAPI application
app = FastAPI(
    title="FastAPI AWS URL Shortener",
    description="A high-performance URL Shortener API with custom JWT-based authentication and SQLAlchemy database integration.",
    version="1.0.0"
)

# Register routers
app.include_router(auth.router)
app.include_router(urls.router)

# --- Global Exception Handlers ---

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """
    Unified format for standard HTTP exceptions.
    """
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "detail": exc.detail
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Detailed, beautiful validation errors for Pydantic schema validation failures.
    """
    error_details = []
    for error in exc.errors():
        # Clean up field location string
        loc = [str(x) for x in error["loc"] if x not in ("body", "query", "path", "header")]
        field = ".".join(loc) if loc else "request"
        error_details.append({
            "field": field,
            "type": error["type"],
            "message": error["msg"]
        })
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "detail": "Request validation failed",
            "errors": error_details
        }
    )

@app.exception_handler(Exception)
async def global_generic_exception_handler(request: Request, exc: Exception):
    """
    Catch-all exception handler to avoid raw traceback exposure in production.
    """
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "detail": f"An unexpected error occurred: {str(exc)}"
        }
    )

# --- Root Redirect Route ---

@app.get("/{short_code}", response_class=RedirectResponse, tags=["Redirection"])
async def redirect_to_original_url(short_code: str, db: Session = Depends(get_db)):
    """
    Redirect a short URL code to its original long URL and increment the click count.
    """
    try:
        # Fetch the short URL record
        url_record = db.query(URL).filter(URL.short_code == short_code).first()
        if not url_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Short URL code '{short_code}' not found."
            )
        
        original_url = url_record.original_url
        
        # Async-like update (non-blocking for redirect flow)
        try:
            url_record.click_count += 1
            db.commit()
        except Exception as click_err:
            db.rollback()
            # We don't block the user's redirection if updating the click counter fails
            print(f"Warning: click count increment failed for {short_code}: {click_err}")
            
        return RedirectResponse(url=original_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Redirection handler failed: {str(e)}"
        )

@app.get("/", tags=["General"])
async def root():
    """
    Root landing greeting.
    """
    return {
        "name": "FastAPI AWS URL Shortener API",
        "status": "healthy",
        "docs_url": "/docs"
    }
