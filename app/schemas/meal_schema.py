from pydantic import BaseModel, Field
from datetime import datetime

class MealCreate(BaseModel):
    meal_type: str = Field(..., example="Déjeuner")
    food_name: str = Field(..., example="Poulet")
    quantity_grams: float = Field(..., gt=0, example=150)

class MealRead(BaseModel):
    id: int
    user_id: int
    meal_type: str
    food_name: str
    calories: float
    created_at: datetime

    class Config:
        from_attributes = True
