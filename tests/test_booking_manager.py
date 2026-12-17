
import pytest

from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.connection import Base
from app.database.models import Lead, BookingRequest, ActivityLog
from app.services.booking_manager import create_booking_request


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    session = TestingSessionLocal()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def hot_lead(db):
    lead = Lead(
        source="website",
        name="Test Customer",
        email="test@example.com",
        message="Interested in website development",
        requirement="Website development",
        score="Hot",
        score_points=90,
        confidence=1.0,
        status="Qualified",
        opted_out=False,
    )

    db.add(lead)
    db.commit()
    db.refresh(lead)

    return lead


def future_datetime():
    return datetime.now(timezone.utc) + timedelta(days=3)


def test_booking_request_created_successfully(db, hot_lead):
    booking = create_booking_request(
        db=db,
        lead_id=hot_lead.id,
        preferred_datetime=future_datetime(),
        idempotency_key="booking-test-001",
    )

    assert booking.id is not None
    assert booking.lead_id == hot_lead.id
    assert booking.status == "REQUESTED"
    assert booking.duration_minutes == 30
    assert booking.meeting_link is None

    activity = (
        db.query(ActivityLog)
        .filter(
            ActivityLog.lead_id == hot_lead.id,
            ActivityLog.action == "CONSULTATION_REQUESTED",
        )
        .first()
    )

    assert activity is not None


def test_duplicate_booking_returns_existing_record(db, hot_lead):
    preferred_time = future_datetime()

    first = create_booking_request(
        db=db,
        lead_id=hot_lead.id,
        preferred_datetime=preferred_time,
        idempotency_key="booking-duplicate-001",
    )

    second = create_booking_request(
        db=db,
        lead_id=hot_lead.id,
        preferred_datetime=preferred_time,
        idempotency_key="booking-duplicate-001",
    )

    assert first.id == second.id

    count = (
        db.query(BookingRequest)
        .filter(BookingRequest.lead_id == hot_lead.id)
        .count()
    )

    assert count == 1


def test_booking_rejected_for_missing_lead(db):
    with pytest.raises(LookupError):
        create_booking_request(
            db=db,
            lead_id=9999,
            preferred_datetime=future_datetime(),
            idempotency_key="missing-lead-001",
        )


def test_booking_rejected_for_opted_out_lead(db, hot_lead):
    hot_lead.opted_out = True
    db.commit()

    with pytest.raises(PermissionError):
        create_booking_request(
            db=db,
            lead_id=hot_lead.id,
            preferred_datetime=future_datetime(),
            idempotency_key="optout-001",
        )


def test_booking_rejected_for_warm_lead(db, hot_lead):
    hot_lead.score = "Warm"
    db.commit()

    with pytest.raises(ValueError, match="only available for Hot"):
        create_booking_request(
            db=db,
            lead_id=hot_lead.id,
            preferred_datetime=future_datetime(),
            idempotency_key="warm-001",
        )


def test_booking_rejected_for_low_confidence(db, hot_lead):
    hot_lead.confidence = 0.50
    db.commit()

    with pytest.raises(ValueError, match="human review"):
        create_booking_request(
            db=db,
            lead_id=hot_lead.id,
            preferred_datetime=future_datetime(),
            idempotency_key="low-confidence-001",
        )


def test_booking_rejected_without_timezone(db, hot_lead):
    naive_datetime = datetime.now() + timedelta(days=3)

    with pytest.raises(ValueError, match="timezone"):
        create_booking_request(
            db=db,
            lead_id=hot_lead.id,
            preferred_datetime=naive_datetime,
            idempotency_key="no-timezone-001",
        )


def test_booking_rejected_for_past_datetime(db, hot_lead):
    past_datetime = datetime.now(timezone.utc) - timedelta(days=1)

    with pytest.raises(ValueError, match="future"):
        create_booking_request(
            db=db,
            lead_id=hot_lead.id,
            preferred_datetime=past_datetime,
            idempotency_key="past-date-001",
        )


def test_booking_rejected_for_empty_idempotency_key(db, hot_lead):
    with pytest.raises(ValueError, match="Idempotency key"):
        create_booking_request(
            db=db,
            lead_id=hot_lead.id,
            preferred_datetime=future_datetime(),
            idempotency_key="   ",
        )
