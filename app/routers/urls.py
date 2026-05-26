import string
import secrets
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.models.url import URL
from app.schemas.url import URLCreate, URLResponse

router = APIRouter(prefix="/api/urls", tags=["URLs"])

def generate_short_code() -> str:
    """
    Generate a 6-character alphanumeric code.
    """
    characters = string.ascii_letters + string.digits
    return "".join(secrets.choice(characters) for _ in range(6))

async def get_unique_short_code(db: Session) -> str:
    """
    Generate a short code and verify that it does not already exist in the database.
    """
    for _ in range(10):  # Maximum retries to prevent infinite loop
        code = generate_short_code()
        try:
            existing = db.query(URL).filter(URL.short_code == code).first()
            if not existing:
                return code
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database check failed: {str(e)}"
            )
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Could not generate a unique short code, please try again."
    )

def validate_url(url: str) -> str:
    """
    Validate and format the original long URL.
    """
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        # If user did not specify protocol, try prepending http://
        if not url.startswith("http://") and not url.startswith("https://"):
            url = "http://" + url
            parsed = urlparse(url)
            if not parsed.scheme or not parsed.netloc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid URL format"
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid URL format"
            )
    return url

@router.post("", response_model=URLResponse, status_code=status.HTTP_201_CREATED)
async def create_short_url(
    payload: URLCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Shorten a long URL into a unique 6-character alphanumeric code.
    """
    original_url = validate_url(payload.original_url.strip())
    short_code = await get_unique_short_code(db)
    
    new_url = URL(
        original_url=original_url,
        short_code=short_code,
        click_count=0,
        owner_id=current_user.id
    )

    try:
        db.add(new_url)
        db.commit()
        db.refresh(new_url)
        
        # Compute fully qualified short url link dynamically
        base_url = str(request.base_url)
        new_url.short_url = f"{base_url}{new_url.short_code}"
        return new_url
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"URL creation failed: {str(e)}"
        )

@router.get("", response_model=list[URLResponse])
async def list_user_urls(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List all short URLs created by the currently logged-in user.
    """
    try:
        urls_list = db.query(URL).filter(URL.owner_id == current_user.id).order_by(URL.created_at.desc()).all()
        
        # Populate dynamic short_url field
        base_url = str(request.base_url)
        for record in urls_list:
            record.short_url = f"{base_url}{record.short_code}"
            
        return urls_list
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch URLs: {str(e)}"
        )

@router.delete("/{short_code}", status_code=status.HTTP_200_OK)
async def delete_short_url(
    short_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a short URL (only by its owner).
    """
    try:
        # Fetch the URL to check existence and ownership
        url_record = db.query(URL).filter(URL.short_code == short_code).first()
        if not url_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Short URL not found"
            )
        
        if url_record.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to delete this URL"
            )
        
        # Execute deletion
        db.delete(url_record)
        db.commit()
        return {"message": f"Short URL code '{short_code}' has been deleted successfully."}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete URL: {str(e)}"
        )
