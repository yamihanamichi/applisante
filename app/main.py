from fastapi import FastAPI, Depends
from sqlalchemy import text
from app.db.database import get_session, init_db
from app.routes.user_routes import router as user_router
from app.routes.activity_routes import router as activity_router
from app.routes.meal_routes import router as meal_router
from app.routes.food_routes import router as food_router



app = FastAPI(title="AppliSante", version="0.1.0")

@app.on_event("startup")
async def on_startup():
    await init_db()
    print("✅ Base de données initialisée avec succès !")

@app.get("/")
def home():
    return {"message": "Bienvenue sur AppliSante 🚀"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/db-test")
async def test_db(session=Depends(get_session)):
    result = await session.execute(text("SELECT now();"))
    current_time = result.scalar()
    return {"status": "connected ✅", "server_time": str(current_time)}

# 🔥 Import et ajout des routes utilisateurs
app.include_router(user_router)
app.include_router(activity_router)
app.include_router(meal_router)
app.include_router(food_router)