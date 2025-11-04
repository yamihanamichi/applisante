from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.db.database import get_session
from app.models.user_model import User
from app.schemas.user_schema import UserCreate, UserRead
from datetime import datetime
from sqlalchemy.future import select
from app.models.meal_model import Meal
from app.models.activity_model import Activity

router = APIRouter(prefix="/users", tags=["Users"])

# ✅ Créer un utilisateur
@router.post("/", response_model=UserRead)
async def create_user(user: UserCreate, session: AsyncSession = Depends(get_session)):
    # Calcul IMC
    imc = round(user.weight / ((user.height / 100) ** 2), 2)

    new_user = User(
        name=user.name,
        age=user.age,
        height=user.height,
        weight=user.weight,
        goal=user.goal,
        imc=imc,
    )

    session.add(new_user)
    await session.commit()
    await session.refresh(new_user)
    return new_user


# ✅ Récupérer tous les utilisateurs
@router.get("/", response_model=list[UserRead])
async def get_all_users(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(User))
    users = result.scalars().all()
    return users

# ✅ Récupérer un utilisateur par son ID
@router.get("/{user_id}", response_model=UserRead)
async def get_user_by_id(user_id: int, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé ❌")

    return user

# ✅ Mettre à jour un utilisateur
@router.put("/{user_id}", response_model=UserRead)
async def update_user(user_id: int, updated_user: UserCreate, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé ❌")

    # Met à jour les champs
    user.name = updated_user.name
    user.age = updated_user.age
    user.height = updated_user.height
    user.weight = updated_user.weight
    user.goal = updated_user.goal
    user.imc = round(user.weight / ((user.height / 100) ** 2), 2)  # recalcul automatique

    await session.commit()
    await session.refresh(user)

    return user

# ✅ Supprimer un utilisateur
@router.delete("/{user_id}")
async def delete_user(user_id: int, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé ❌")

    await session.delete(user)
    await session.commit()

    return {"message": f"Utilisateur {user.name} supprimé avec succès ✅"}

# ✅ Calculer les besoins caloriques d’un utilisateur
@router.get("/{user_id}/calories")
async def get_calorie_needs(user_id: int, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")

    # Calcul du BMR
    if user.gender.lower() == "homme":
        bmr = 10 * user.weight + 6.25 * user.height - 5 * user.age + 5
    else:
        bmr = 10 * user.weight + 6.25 * user.height - 5 * user.age - 161

    # Facteur activité
    activity_factors = {
        "faible": 1.2,
        "modérée": 1.55,
        "élevée": 1.9
    }
    activity_factor = activity_factors.get(user.activity_level.lower(), 1.2)

    maintenance = bmr * activity_factor

    # Ajustement selon l’objectif
    if user.goal == "perte":
        calories = maintenance - 500
    elif user.goal == "prise":
        calories = maintenance + 500
    else:
        calories = maintenance

    return {
        "nom": user.name,
        "bmr": round(bmr, 2),
        "maintenance": round(maintenance, 2),
        "objectif": user.goal,
        "calories_cibles": round(calories, 2)
    }

@router.get("/{user_id}/daily_summary")
async def get_daily_summary(user_id: int, session: AsyncSession = Depends(get_session)):
    # 1️⃣ Récupération de l'utilisateur
    result_user = await session.execute(select(User).where(User.id == user_id))
    user = result_user.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")

    # 2️⃣ Date du jour (minuit -> maintenant)
    now = datetime.utcnow()
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # 3️⃣ Requêtes repas + activités du jour
    result_meals = await session.execute(
        select(Meal).where(Meal.user_id == user_id, Meal.created_at >= start_of_day)
    )
    result_activities = await session.execute(
        select(Activity).where(Activity.user_id == user_id, Activity.created_at >= start_of_day)
    )

    meals = result_meals.scalars().all()
    activities = result_activities.scalars().all()

    total_calories_meals = sum(m.calories for m in meals)
    total_calories_burned = sum(a.calories_burned for a in activities)

    # 4️⃣ Calcul des besoins journaliers (BMR)
    bmr = 10 * user.weight + 6.25 * user.height - 5 * user.age + 5
    maintenance = bmr * 1.55  # activité modérée

    if user.goal == "perte":
        target = maintenance - 500
    elif user.goal == "prise":
        target = maintenance + 300
    else:
        target = maintenance

    # 5️⃣ Calcul du bilan
    net_calories = total_calories_meals - total_calories_burned
    difference = round(net_calories - target, 2)

    if difference < -300:
        message = "⚠️ Tu es en fort déficit calorique aujourd'hui, attention à ne pas manquer d'énergie."
    elif -300 <= difference <= 300:
        message = "✅ Tu es dans ta zone cible, parfait !"
    else:
        message = "🍔 Tu as dépassé ton objectif calorique aujourd'hui, essaye de compenser demain."

    # 6️⃣ Calcul de l'IMC
    imc = round(user.weight / ((user.height / 100) ** 2), 2)

    # 7️⃣ Rapport complet
    return {
        "user": user.name,
        "objectif": user.goal,
        "imc": imc,
        "calories_cibles": round(target, 2),
        "calories_consommees": total_calories_meals,
        "calories_brulees": total_calories_burned,
        "bilan_du_jour": difference,
        "message_du_coach": message,
        "repas_du_jour": [
            {"type": m.meal_type, "aliment": m.food_name, "calories": m.calories}
            for m in meals
        ],
        "activites_du_jour": [
            {"type": a.type, "duree": a.duration, "calories_brulees": a.calories_burned}
            for a in activities
        ]
    }

@router.get("/{user_id}/weekly_summary")
async def get_weekly_summary(user_id: int, session: AsyncSession = Depends(get_session)):
    from datetime import datetime, timedelta

    # Récupération de l'utilisateur
    result_user = await session.execute(select(User).where(User.id == user_id))
    user = result_user.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")

    # Période des 7 derniers jours
    now = datetime.utcnow()
    start_date = now - timedelta(days=7)

    # Repas et activités de la semaine
    result_meals = await session.execute(
        select(Meal).where(Meal.user_id == user_id, Meal.created_at >= start_date)
    )
    result_activities = await session.execute(
        select(Activity).where(Activity.user_id == user_id, Activity.created_at >= start_date)
    )

    meals = result_meals.scalars().all()
    activities = result_activities.scalars().all()

    total_meals = sum(m.calories for m in meals)
    total_burned = sum(a.calories_burned for a in activities)

    # Besoin quotidien cible
    bmr = 10 * user.weight + 6.25 * user.height - 5 * user.age + 5
    maintenance = bmr * 1.55
    if user.goal == "perte":
        target = maintenance - 500
    elif user.goal == "prise":
        target = maintenance + 300
    else:
        target = maintenance

    # Moyenne journalière sur 7 jours
    avg_consumed = total_meals / 7
    avg_burned = total_burned / 7
    avg_net = avg_consumed - avg_burned
    difference = round(avg_net - target, 2)

    # Interprétation coach
    if difference < -300:
        message = "Tu es globalement en déficit cette semaine 💪 continue mais surveille ton énergie."
    elif -300 <= difference <= 300:
        message = "Semaine équilibrée 👌 tu respectes bien ton objectif."
    else:
        message = "Tu as tendance à dépasser tes besoins 🔥 essaie d'ajuster ton alimentation."

    return {
        "user": user.name,
        "objectif": user.goal,
        "calories_cibles_journalieres": round(target, 2),
        "total_calories_consommees": total_meals,
        "total_calories_brulees": total_burned,
        "moyenne_calories_consommees_par_jour": round(avg_consumed, 2),
        "moyenne_calories_brulees_par_jour": round(avg_burned, 2),
        "bilan_moyen_journalier": difference,
        "message_du_coach": message,
        "nombre_repas": len(meals),
        "nombre_activites": len(activities)
    }
