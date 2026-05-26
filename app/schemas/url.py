from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field, HttpUrl

class URLCreate(BaseModel):
    original_url: str = Field(..., description="The original long URL to be shortened")

class URLResponse(BaseModel):
    id: UUID
    original_url: str
    short_code: str
    click_count: int
    created_at: datetime
    owner_id: UUID
    short_url: str | None = Field(None, description="The complete shortened URL redirect link")

    class Config:
        from_attributes = True
