from pydantic import BaseModel, Field
from datetime import datetime

class ActivityCreate(BaseModel):
    type: str = Field(..., example="Boxe")
    duration: float = Field(..., gt=0, example=60)  # en minutes

class ActivityRead(BaseModel):
    id: int
    user_id: int
    type: str
    duration: float
    calories_burned: float
    created_at: datetime

    class Config:
        from_attributes = True
