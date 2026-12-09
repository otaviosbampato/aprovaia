from datetime import date

from sqlalchemy import Date, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AgeRefusalCounter(Base):
    """Contador agregado diário de cadastros recusados por idade. Sem dados pessoais."""

    __tablename__ = "age_refusal_counters"

    day: Mapped[date] = mapped_column(Date, primary_key=True)
    count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
