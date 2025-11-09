"""Tests for item CRUD operations."""

from sqlmodel import Session

from skyglass_backend import db
from skyglass_backend.models.item import ItemCreate
from skyglass_backend.tests.testing_utils.user import create_random_user
from skyglass_backend.tests.testing_utils.utils import random_lower_string


def test_create_item(db_session: Session) -> None:
    """Test creating a new item."""
    title = random_lower_string()
    description = random_lower_string()
    item_in = ItemCreate(title=title, description=description)
    user = create_random_user(db_session)
    assert user.id is not None
    item = db.item.create_item(session=db_session, item_in=item_in, owner_id=user.id)
    assert item.title == title
    assert item.description == description
    assert item.owner_id == user.id
    assert item.id is not None


def test_create_item_minimal(db_session: Session) -> None:
    """Test creating an item with minimal data (no description)."""
    title = random_lower_string()
    item_in = ItemCreate(title=title)
    user = create_random_user(db_session)
    assert user.id is not None
    item = db.item.create_item(session=db_session, item_in=item_in, owner_id=user.id)
    assert item.title == title
    assert item.description is None
    assert item.owner_id == user.id
    assert item.id is not None


def test_create_item_with_different_owners(db_session: Session) -> None:
    """Test creating items with different owners."""
    user1 = create_random_user(db_session)
    user2 = create_random_user(db_session)
    assert user1.id is not None
    assert user2.id is not None

    title1 = random_lower_string()
    item_in1 = ItemCreate(title=title1, description="Item for user 1")
    item1 = db.item.create_item(session=db_session, item_in=item_in1, owner_id=user1.id)

    title2 = random_lower_string()
    item_in2 = ItemCreate(title=title2, description="Item for user 2")
    item2 = db.item.create_item(session=db_session, item_in=item_in2, owner_id=user2.id)

    assert item1.owner_id == user1.id
    assert item2.owner_id == user2.id
    assert item1.owner_id != item2.owner_id
