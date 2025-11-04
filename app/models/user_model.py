from sqlalchemy import Column, Integer, String, Float
from app.db.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    age = Column(Integer, nullable=False)
    height = Column(Float, nullable=False)
    weight = Column(Float, nullable=False)
    goal = Column(String, nullable=False)  # perte, maintien, prise
    imc = Column(Float)

    # 🆕 nouveaux champs :
    gender = Column(String, nullable=False, default="homme")  # homme / femme
    activity_level = Column(String, nullable=False, default="modérée")  # faible / modérée / élevée
