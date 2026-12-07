"""Tables owned by pricing (MAIN_PLAN 10.2): catalogue, rating tables and saved quotes."""

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    Sequence,
    Text,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base

quote_ref_seq = Sequence("quote_ref_seq", start=1, metadata=Base.metadata)


class Insurer(Base):
    """An insurance company."""

    __tablename__ = "insurers"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text)


class Plan(Base):
    """A health plan with the features shown to customers."""

    __tablename__ = "plans"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    insurer_id: Mapped[str] = mapped_column(ForeignKey("insurers.id"))
    name: Mapped[str] = mapped_column(Text)
    product_line: Mapped[str] = mapped_column(Text, default="HEALTH")
    room_rent: Mapped[str] = mapped_column(Text)
    copay_pct: Mapped[int] = mapped_column(Integer)
    ped_wait_months: Mapped[int] = mapped_column(Integer)
    restoration: Mapped[str] = mapped_column(Text)
    maternity: Mapped[str] = mapped_column(Text)
    maternity_covered: Mapped[bool] = mapped_column(Boolean)
    cashless_hospitals: Mapped[int] = mapped_column(Integer)
    claim_settlement_pct: Mapped[int] = mapped_column(Integer)
    popular: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(Text, default="ACTIVE")


class RatingBase(Base):
    """Base annual premium per plan, sum insured and rating version."""

    __tablename__ = "rating_base"

    plan_id: Mapped[str] = mapped_column(ForeignKey("plans.id"), primary_key=True)
    sum_insured: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    version: Mapped[str] = mapped_column(Text, primary_key=True)
    base_inr: Mapped[int] = mapped_column(BigInteger)


class RatingFactor(Base):
    """Family-type factors and age-band factors (age bands use min_age and max_age)."""

    __tablename__ = "rating_factors"

    factor_type: Mapped[str] = mapped_column(Text, primary_key=True)
    key: Mapped[str] = mapped_column(Text, primary_key=True)
    version: Mapped[str] = mapped_column(Text, primary_key=True)
    value: Mapped[Decimal] = mapped_column(Numeric(4, 2))
    min_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_age: Mapped[int | None] = mapped_column(Integer, nullable=True)


class Addon(Base):
    """An optional add-on with its yearly price."""

    __tablename__ = "addons"

    code: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    price_inr: Mapped[int] = mapped_column(BigInteger)


class PricingConfig(Base):
    """Key and value settings: online_discount_pct, tax_rate_pct, rating_version, etc."""

    __tablename__ = "pricing_config"

    key: Mapped[str] = mapped_column(Text, primary_key=True)
    value: Mapped[str] = mapped_column(Text)


class Quote(Base):
    """A saved quote with its full breakdown and a validity date."""

    __tablename__ = "quotes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    quote_ref: Mapped[str] = mapped_column(Text, unique=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    plan_id: Mapped[str] = mapped_column(ForeignKey("plans.id"))
    sum_insured: Mapped[int] = mapped_column(BigInteger)
    members: Mapped[list] = mapped_column(JSONB)
    addons: Mapped[list] = mapped_column(JSONB)
    family_type: Mapped[str] = mapped_column(Text)
    eldest_age: Mapped[int] = mapped_column(Integer)
    base_inr: Mapped[int] = mapped_column(BigInteger)
    family_factor: Mapped[Decimal] = mapped_column(Numeric(4, 2))
    age_factor: Mapped[Decimal] = mapped_column(Numeric(4, 2))
    plan_premium_inr: Mapped[int] = mapped_column(BigInteger)
    discount_inr: Mapped[int] = mapped_column(BigInteger)
    addons_inr: Mapped[int] = mapped_column(BigInteger)
    taxes_inr: Mapped[int] = mapped_column(BigInteger)
    total_inr: Mapped[int] = mapped_column(BigInteger)
    rating_version: Mapped[str] = mapped_column(Text)
    valid_till: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
