from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.db.database import Base

class Meal(Base):
    __tablename__ = "meals"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    meal_type = Column(String, nullable=False)  # petit-dejeuner, déjeuner, dîner, etc.
    food_name = Column(String, nullable=False)
    calories = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # relation avec l'utilisateur
    user = relationship("User", backref="meals")
