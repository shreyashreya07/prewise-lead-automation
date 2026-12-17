
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.connection import Base
from app.database.models import Lead, ActivityLog, FollowUpAttempt
from app.services.followup_manager import queue_followup


@pytest.fixture
def db_session():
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

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def test_lead(db_session):
    lead = Lead(
        source="instagram",
        name="Test Customer",
        email="followup@example.com",
        message="I need a business website.",
        opted_out=False,
        followup_count=0,
    )

    db_session.add(lead)
    db_session.commit()
    db_session.refresh(lead)

    return lead


def test_followup_queued_successfully(db_session, test_lead):
    response = queue_followup(
        db=db_session,
        lead_id=test_lead.id,
        message="Thank you for your interest.",
        channel="email",
        idempotency_key="followup-001",
    )

    assert response["status"] == "QUEUED"
    assert response["followup_count"] == 1

    attempt = db_session.query(FollowUpAttempt).first()

    assert attempt is not None
    assert attempt.status == "QUEUED"

    assert db_session.query(ActivityLog).filter_by(
        lead_id=test_lead.id,
        action="Follow-up Queued",
    ).count() == 1


def test_opted_out_lead_cannot_receive_followup(
    db_session,
    test_lead,
):
    test_lead.opted_out = True
    db_session.commit()

    with pytest.raises(PermissionError):
        queue_followup(
            db_session,
            test_lead.id,
            "Follow-up message",
            "email",
            "followup-002",
        )

    assert test_lead.followup_count == 0
    assert db_session.query(FollowUpAttempt).count() == 0


def test_maximum_followups_enforced(db_session, test_lead):
    test_lead.followup_count = 2
    db_session.commit()

    with pytest.raises(ValueError):
        queue_followup(
            db_session,
            test_lead.id,
            "Another follow-up",
            "email",
            "followup-003",
        )

    assert db_session.query(FollowUpAttempt).count() == 0


def test_duplicate_followup_is_not_created(
    db_session,
    test_lead,
):
    first_response = queue_followup(
        db_session,
        test_lead.id,
        "Thank you for your interest.",
        "email",
        "followup-004",
    )

    second_response = queue_followup(
        db_session,
        test_lead.id,
        "Thank you for your interest.",
        "email",
        "followup-004",
    )

    assert first_response["followup_id"] == second_response["followup_id"]
    assert second_response["message"] == "Duplicate follow-up request"

    assert test_lead.followup_count == 1
    assert db_session.query(FollowUpAttempt).count() == 1


def test_missing_lead_rejected(db_session):
    with pytest.raises(LookupError):
        queue_followup(
            db_session,
            9999,
            "Follow-up message",
            "email",
            "followup-005",
        )
