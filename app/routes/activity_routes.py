from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.db.database import get_session
from app.models.activity_model import Activity
from app.models.user_model import User
from app.schemas.activity_schema import ActivityCreate, ActivityRead
from datetime import datetime, timedelta
from fastapi import Query


router = APIRouter(prefix="/activities", tags=["Activities"])

# 🔹 Facteur de calories approximatif par type d'activité (kcal/minute)
CALORIE_FACTORS = {
    "boxe": 10,
    "course": 12,
    "marche": 4,
    "musculation": 8,
    "natation": 9,
    "velo": 7,
}

@router.post("/{user_id}", response_model=ActivityRead)
async def create_activity(user_id: int, activity: ActivityCreate, session: AsyncSession = Depends(get_session)):
    # Vérifier si l'utilisateur existe
    result = await session.execute(select(User).filter(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")

    # Calcul calories brûlées
    factor = CALORIE_FACTORS.get(activity.type.lower(), 6)  # 6 = par défaut si non trouvé
    calories_burned = round(factor * activity.duration, 2)

    new_activity = Activity(
        user_id=user_id,
        type=activity.type,
        duration=activity.duration,
        calories_burned=calories_burned,
    )

    session.add(new_activity)
    await session.commit()
    await session.refresh(new_activity)
    return new_activity


@router.get("/{user_id}", response_model=list[ActivityRead])
async def get_user_activities(user_id: int, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Activity).filter(Activity.user_id == user_id))
    return result.scalars().all()


# ✅ Récupérer toutes les activités d’un utilisateur
@router.get("/{user_id}", response_model=list[ActivityRead])
async def get_activities(user_id: int, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(Activity).where(Activity.user_id == user_id)
    )
    activities = result.scalars().all()

    if not activities:
        raise HTTPException(status_code=404, detail="Aucune activité trouvée pour cet utilisateur")

    return activities

# ✅ Récupérer le total des calories brûlées par un utilisateur
@router.get("/{user_id}/total_calories")
async def get_total_calories(user_id: int, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(Activity).where(Activity.user_id == user_id)
    )
    activities = result.scalars().all()

    if not activities:
        raise HTTPException(status_code=404, detail="Aucune activité trouvée pour cet utilisateur")

    total_calories = sum(activity.calories_burned for activity in activities)
    total_duration = sum(activity.duration for activity in activities)

    return {
        "user_id": user_id,
        "nombre_activites": len(activities),
        "duree_totale_minutes": total_duration,
        "calories_brulees_totales": total_calories
    }

@router.get("/{user_id}/total_calories_by_period")
async def get_total_calories_by_period(
    user_id: int,
    period: str = Query("day", enum=["day", "week", "month"]),
    session: AsyncSession = Depends(get_session)
):
    # Déterminer la date de début selon la période demandée
    now = datetime.utcnow()
    if period == "day":
        start_date = now - timedelta(days=1)
    elif period == "week":
        start_date = now - timedelta(weeks=1)
    elif period == "month":
        start_date = now - timedelta(days=30)

    # Requête sur les activités de la période
    result = await session.execute(
        select(Activity).where(
            Activity.user_id == user_id,
            Activity.created_at >= start_date
        )
    )

    activities = result.scalars().all()

    total_duration = sum(a.duration for a in activities)
    total_calories = sum(a.calories_burned for a in activities)

    return {
        "user_id": user_id,
        "periode": period,
        "duree_totale_minutes": total_duration,
        "calories_brulees_totales": total_calories,
        "nombre_activites": len(activities)
    }

@router.get("/{user_id}/remaining_calories")
async def get_remaining_calories(user_id: int, session: AsyncSession = Depends(get_session)):
    from app.models.meal_model import Meal

    # 1️⃣ Récupérer l'utilisateur
    result_user = await session.execute(select(User).where(User.id == user_id))
    user = result_user.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")

    # 2️⃣ Calcul du besoin calorique de maintien (BMR * activité)
    bmr = 10 * user.weight + 6.25 * user.height - 5 * user.age + 5
    maintenance = bmr * 1.55  # activité modérée

    # 3️⃣ Ajustement selon l’objectif
    if user.goal == "perte":
        calories_cibles = maintenance - 500
    elif user.goal == "prise":
        calories_cibles = maintenance + 300
    else:
        calories_cibles = maintenance

    # 4️⃣ Récupérer les repas et activités du jour
    now = datetime.utcnow()
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)

    result_activities = await session.execute(
        select(Activity).where(Activity.user_id == user_id, Activity.created_at >= start_of_day)
    )
    result_meals = await session.execute(
        select(Meal).where(Meal.user_id == user_id, Meal.created_at >= start_of_day)
    )

    activities = result_activities.scalars().all()
    meals = result_meals.scalars().all()

    calories_brulees = sum(a.calories_burned for a in activities)
    calories_consommees = sum(m.calories for m in meals)

    # 5️⃣ Calcul du bilan énergétique
    balance = calories_consommees - calories_brulees
    difference = round(balance - calories_cibles, 2)

    # 6️⃣ Message personnalisé selon la situation
    if difference < -300:
        message = "⚠️ Tu es en fort déficit calorique aujourd'hui, attention à ne pas manquer d'énergie."
    elif -300 <= difference <= 300:
        message = "✅ Tu es dans ta zone cible, parfait !"
    elif difference > 300:
        message = "🍔 Tu as dépassé ton objectif calorique aujourd'hui, essaye de compenser demain."
    else:
        message = "ℹ️ Journée neutre, continue à suivre tes apports."

    # 7️⃣ Résumé global
    return {
        "user": user.name,
        "objectif": user.goal,
        "calories_cibles": round(calories_cibles, 2),
        "calories_consommees": round(calories_consommees, 2),
        "calories_brulees": round(calories_brulees, 2),
        "bilan_du_jour": round(difference, 2),
        "message_du_coach": message
    }
