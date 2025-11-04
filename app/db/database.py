import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# Base commune à tous les modèles
Base = declarative_base()

# Création du moteur asynchrone
engine = create_async_engine(DATABASE_URL, echo=True)

# Création de la session asynchrone
AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Dépendance pour FastAPI
async def get_session():
    async with AsyncSessionLocal() as session:
        yield session

# Fonction pour créer les tables
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Base de données initialisée avec succès !")
