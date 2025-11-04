from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.db.database import get_session
from app.models.meal_model import Meal
from app.models.user_model import User
from app.schemas.meal_schema import MealCreate, MealRead
from app.data.food_data import FOOD_DATABASE  # 💥 base d'aliments

router = APIRouter(prefix="/meals", tags=["Meals"])

# ✅ Ajouter un repas (calcul automatique des calories)
@router.post("/{user_id}", response_model=MealRead)
async def add_meal(user_id: int, meal: MealCreate, session: AsyncSession = Depends(get_session)):
    # Vérifier si l'utilisateur existe
    result = await session.execute(select(User).filter(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")

    # Vérifier que l'aliment existe dans la base
    food = meal.food_name.lower()
    calories_per_100g = FOOD_DATABASE.get(food)

    if not calories_per_100g:
        raise HTTPException(
            status_code=404,
            detail=f"L'aliment '{food}' n'existe pas dans la base de données"
        )

    # Calcul des calories selon la quantité indiquée
    total_calories = round((calories_per_100g * meal.quantity_grams) / 100, 2)

    # Création du repas
    new_meal = Meal(
        user_id=user_id,
        meal_type=meal.meal_type,
        food_name=meal.food_name,
        calories=total_calories,
    )
    session.add(new_meal)
    await session.commit()
    await session.refresh(new_meal)
    return new_meal


# ✅ Récupérer tous les repas d’un utilisateur
@router.get("/{user_id}", response_model=list[MealRead])
async def get_user_meals(user_id: int, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Meal).where(Meal.user_id == user_id))
    meals = result.scalars().all()
    return meals


# ✅ Calcul total des calories consommées
@router.get("/{user_id}/total_calories")
async def get_total_meal_calories(user_id: int, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Meal).where(Meal.user_id == user_id))
    meals = result.scalars().all()

    total_calories = sum(m.calories for m in meals)
    return {
        "user_id": user_id,
        "nombre_repas": len(meals),
        "calories_total": total_calories
    }
