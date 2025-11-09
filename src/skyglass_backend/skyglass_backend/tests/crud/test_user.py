"""Tests for user CRUD operations."""

import time

from fastapi.encoders import jsonable_encoder
from sqlmodel import Session

from skyglass_backend import crud
from skyglass_backend.core.security import verify_password
from skyglass_backend.models.user import User, UserCreate, UserRole, UserUpdate
from skyglass_backend.tests.utils.utils import random_email, random_lower_string


def test_create_user(db_session: Session) -> None:
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    assert user.email == email
    assert hasattr(user, "hashed_password")


def test_authenticate_user(db_session: Session) -> None:
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    authenticated_user = crud.user.authenticate(
        session=db_session, email=email, password=password
    )
    assert authenticated_user
    assert user.email == authenticated_user.email


def test_not_authenticate_user(db_session: Session) -> None:
    email = random_email()
    password = random_lower_string()
    user = crud.user.authenticate(session=db_session, email=email, password=password)
    assert user is None


def test_check_if_user_is_active(db_session: Session) -> None:
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    assert user.is_active is True


def test_check_if_user_is_active_inactive(db_session: Session) -> None:
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password, disabled=True)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    assert user.is_active


def test_check_if_user_is_admin(db_session: Session) -> None:
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password, role=UserRole.ADMIN)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    assert user.role == UserRole.ADMIN
    assert user.is_admin is True


def test_check_if_user_is_normal_user(db_session: Session) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    assert user.role == UserRole.FREE


def test_get_user(db_session: Session) -> None:
    password = random_lower_string()
    username = random_email()
    user_in = UserCreate(email=username, password=password, role=UserRole.ADMIN)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    user_2 = db_session.get(User, user.id)
    assert user_2
    assert user.email == user_2.email
    assert jsonable_encoder(user) == jsonable_encoder(user_2)


def test_update_user(db_session: Session) -> None:
    password = random_lower_string()
    email = random_email()
    user_in = UserCreate(email=email, password=password, role=UserRole.ADMIN)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    new_password = random_lower_string()
    user_in_update = UserUpdate(password=new_password, role=UserRole.ADMIN)
    if user.id is not None:
        crud.user.update_user(session=db_session, db_user=user, user_in=user_in_update)
    user_2 = db_session.get(User, user.id)
    assert user_2
    assert user.email == user_2.email
    assert verify_password(new_password, user_2.hashed_password)


def test_user_timestamps_on_creation(db_session: Session) -> None:
    """Test that created_at and updated_at are set when user is created."""
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    assert user.created_at is not None
    assert user.updated_at is not None
    # created_at and updated_at should be very close (within a second)
    time_diff = (user.updated_at - user.created_at).total_seconds()
    assert abs(time_diff) < 1


def test_user_updated_at_changes_on_update(db_session: Session) -> None:
    """Test that updated_at is automatically updated when user is modified."""
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    original_updated_at = user.updated_at
    original_created_at = user.created_at

    # Wait a bit to ensure timestamp difference
    time.sleep(0.1)

    # Update user - crud.user.update_user commits the transaction
    user_in_update = UserUpdate(full_name="New Name")
    updated_user = crud.user.update_user(
        session=db_session, db_user=user, user_in=user_in_update
    )

    # updated_at should have changed (trigger fires on commit)
    assert updated_user.updated_at > original_updated_at
    # created_at should remain unchanged
    assert updated_user.created_at == original_created_at


def test_user_created_at_immutable(db_session: Session) -> None:
    """Test that created_at does not change when user is updated."""
    import time

    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    original_created_at = user.created_at

    # Wait and update
    time.sleep(0.1)
    user_in_update = UserUpdate(full_name="Updated Name")
    crud.user.update_user(session=db_session, db_user=user, user_in=user_in_update)
    db_session.refresh(user)

    # created_at should not change
    assert user.created_at == original_created_at


def test_is_admin_property_for_free_user(db_session: Session) -> None:
    """Test that is_admin property returns False for FREE role."""
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password, role=UserRole.FREE)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    assert user.is_admin is False


def test_is_admin_property_for_pro_user(db_session: Session) -> None:
    """Test that is_admin property returns False for PRO role."""
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password, role=UserRole.PRO)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    assert user.is_admin is False


def test_is_admin_property_for_enterprise_user(db_session: Session) -> None:
    """Test that is_admin property returns False for ENTERPRISE role."""
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password, role=UserRole.ENTERPRISE)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    assert user.is_admin is False


def test_create_user_with_pro_role(db_session: Session) -> None:
    """Test creating a user with PRO role."""
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password, role=UserRole.PRO)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    assert user.role == UserRole.PRO
    assert user.is_admin is False


def test_create_user_with_enterprise_role(db_session: Session) -> None:
    """Test creating a user with ENTERPRISE role."""
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password, role=UserRole.ENTERPRISE)
    user = crud.user.create_user(session=db_session, user_create=user_in)
    assert user.role == UserRole.ENTERPRISE
    assert user.is_admin is False
