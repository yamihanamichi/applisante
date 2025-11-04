from fastapi import APIRouter, Query
from app.data.food_data import FOOD_DATABASE

router = APIRouter(prefix="/foods", tags=["Foods"])

@router.get("/search")
async def search_foods(query: str = Query(..., min_length=2, description="Rechercher un aliment")):
    """
    🔍 Recherche d’aliments dans la base locale FOOD_DATABASE.
    """
    query = query.lower()
    results = [
        {"food": food, "calories_per_100g": kcal}
        for food, kcal in FOOD_DATABASE.items()
        if query in food.lower()
    ]

    if not results:
        return {"message": f"Aucun aliment trouvé pour '{query}' 😕"}

    return {"count": len(results), "results": results}
