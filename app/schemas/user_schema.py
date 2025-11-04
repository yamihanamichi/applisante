from pydantic import BaseModel, Field

# ✅ Modèle utilisé quand on reçoit des données du client (POST)
class UserCreate(BaseModel):
    name: str = Field(..., example="Aidan")
    age: int = Field(..., ge=0, le=120, example=25)
    height: float = Field(..., gt=0, example=179.0)
    weight: float = Field(..., gt=0, example=100.0)
    goal: str = Field(..., example="perte")
    gender: str = Field(..., example="homme")  # 🆕 ajouté
    activity_level: str = Field(..., example="modérée")  # 🆕 ajouté


# ✅ Modèle utilisé pour renvoyer des données (GET)
class UserRead(BaseModel):
    id: int
    name: str
    age: int
    height: float
    weight: float
    goal: str
    imc: float
    gender: str
    activity_level: str

    class Config:
        from_attributes = True  # nouveau nom de orm_mode
