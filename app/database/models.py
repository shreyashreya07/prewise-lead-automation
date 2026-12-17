
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    Text,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.sql import func

from app.database.connection import Base


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)

    source = Column(String(50), nullable=False)

    name = Column(String(100), nullable=True)
    email = Column(String(150), nullable=True, index=True)
    phone = Column(String(20), nullable=True, index=True)
    company = Column(String(150), nullable=True)

    message = Column(Text, nullable=False)

    requirement = Column(Text, nullable=True)
    budget = Column(Float, nullable=True)
    timeline = Column(String(100), nullable=True)
    decision_maker = Column(Boolean, nullable=True)
    location = Column(String(150), nullable=True)

    score = Column(String(20), nullable=True)
    score_points = Column(Integer, nullable=True)
    reason = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)

    status = Column(
        String(50),
        default="New",
        nullable=False
    )

    owner = Column(String(100), nullable=True)

    opted_out = Column(Boolean, default=False)
    followup_count = Column(Integer, default=0)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at = Column(
        DateTime(timezone=True),
        onupdate=func.now()
    )


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)

    lead_id = Column(
        Integer,
        ForeignKey("leads.id"),
        nullable=False
    )

    action = Column(String(100), nullable=False)
    details = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class WebhookEvent(Base):
    __tablename__ = "webhook_events"

    __table_args__ = (
        UniqueConstraint(
            "source",
            "event_id",
            name="uq_webhook_source_event"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    source = Column(String(50), nullable=False)
    event_id = Column(String(255), nullable=False)

    status = Column(
        String(30),
        default="PROCESSING",
        nullable=False
    )

    response_json = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    completed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )


class FollowUpAttempt(Base):
    __tablename__ = "followup_attempts"

    __table_args__ = (
        UniqueConstraint(
            "lead_id",
            "idempotency_key",
            name="uq_lead_followup_idempotency",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    lead_id = Column(
        Integer,
        ForeignKey("leads.id"),
        nullable=False,
    )

    idempotency_key = Column(
        String(255),
        nullable=False,
    )

    channel = Column(String(50), nullable=False)

    message = Column(Text, nullable=False)

    status = Column(
        String(30),
        default="QUEUED",
        nullable=False,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )


class BookingRequest(Base):
    __tablename__ = "booking_requests"

    __table_args__ = (
        UniqueConstraint(
            "lead_id",
            "idempotency_key",
            name="uq_lead_booking_idempotency",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    lead_id = Column(
        Integer,
        ForeignKey("leads.id"),
        nullable=False,
        index=True,
    )

    idempotency_key = Column(
        String(200),
        nullable=False,
    )

    preferred_datetime = Column(
        DateTime(timezone=True),
        nullable=False,
    )

    duration_minutes = Column(
        Integer,
        default=30,
        nullable=False,
    )

    status = Column(
        String(30),
        default="REQUESTED",
        nullable=False,
    )

    meeting_link = Column(String(500), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
