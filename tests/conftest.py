"""Shared pytest fixtures — the ONLY place for cross-module test fixtures.

Provides:
  - db_session      : AsyncSession backed by in-memory SQLite (fresh schema per test)
  - client          : async httpx client wired to the FastAPI app with get_db overridden
  - auth_headers    : Bearer header for a fake authenticated admin user (sub=1)
  - make_headers    : factory for Bearer headers of any (user_id, role) pair
  - user_factory / doctor_factory / patient_factory / assignment_factory :
                      row factories bound to db_session for test setup
"""

import uuid
from collections.abc import AsyncGenerator
from datetime import date

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.common.security import create_access_token, hash_password
from app.database.db import get_db
from app.database.session import Base
from app.main import app
from app.modules.assignment.model.assignment_model import Assignment
from app.modules.doctor.model.doctor_model import Doctor
from app.modules.patient.model.patient_model import Patient
from app.modules.user.model.user_model import User

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Fresh schema per test.

    NOTE: creating tables from model metadata is a TEST-ONLY shortcut;
    production schema is owned exclusively by Alembic (RULES.md §7).
    """
    engine = create_async_engine(
        TEST_DATABASE_URL,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Async test client with get_db overridden to the test session."""

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers() -> dict[str, str]:
    """Bearer token for a fake authenticated admin (sub MUST be numeric — services parse it)."""
    token = create_access_token({"sub": "1", "role": "admin"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def make_headers():
    """Factory: Bearer headers for any (user_id, role) pair."""

    def _make(user_id: int, role: str = "user") -> dict[str, str]:
        token = create_access_token({"sub": str(user_id), "role": role})
        return {"Authorization": f"Bearer {token}"}

    return _make


@pytest_asyncio.fixture
async def user_factory(db_session: AsyncSession):
    """Create User rows on demand (unique email per call)."""

    async def _create(
        name: str = "Test User",
        email: str | None = None,
        password: str = "Password123",
        role: str = "user",
        phone: str | None = None,
    ) -> User:
        user = User(
            name=name,
            email=email or f"{uuid.uuid4().hex[:10]}@test.com",
            hashed_password=hash_password(password),
            role=role,
            phone=phone,
        )
        db_session.add(user)
        await db_session.flush()
        return user

    return _create


@pytest_asyncio.fixture
async def doctor_factory(db_session: AsyncSession, user_factory):
    """Create Doctor rows on demand (auto-creates the backing user)."""

    async def _create(
        user_id: int | None = None,
        specialization: str = "General Medicine",
        license_number: str | None = None,
        years_experience: int | None = 3,
    ) -> Doctor:
        if user_id is None:
            user = await user_factory()
            user_id = user.id
        doctor = Doctor(
            user_id=user_id,
            specialization=specialization,
            license_number=license_number or f"LIC-{uuid.uuid4().hex[:8].upper()}",
            years_experience=years_experience,
        )
        db_session.add(doctor)
        await db_session.flush()
        return doctor

    return _create


@pytest_asyncio.fixture
async def patient_factory(db_session: AsyncSession):
    """Create Patient rows on demand."""

    async def _create(
        name: str = "John Doe",
        age: int = 30,
        dob: date | None = None,
        phone: str | None = None,
        created_by: int = 1,
        **overrides,
    ) -> Patient:
        patient = Patient(
            name=name,
            age=age,
            dob=dob or date(1994, 5, 1),
            phone=phone or "9000000000",
            created_by=created_by,
            **overrides,
        )
        db_session.add(patient)
        await db_session.flush()
        return patient

    return _create


@pytest_asyncio.fixture
async def assignment_factory(db_session: AsyncSession, patient_factory, doctor_factory):
    """Create Assignment rows on demand (auto-creates patient + doctor)."""

    async def _create(
        patient_id: int | None = None,
        doctor_id: int | None = None,
        notes: str | None = None,
        assigned_by: int = 1,
        is_active: bool = True,
    ) -> Assignment:
        if patient_id is None:
            patient_id = (await patient_factory()).id
        if doctor_id is None:
            doctor_id = (await doctor_factory()).id
        assignment = Assignment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            notes=notes,
            assigned_by=assigned_by,
            is_active=is_active,
        )
        db_session.add(assignment)
        await db_session.flush()
        return assignment

    return _create
