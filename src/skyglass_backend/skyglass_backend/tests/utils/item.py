"""Item test utilities."""

from sqlmodel import Session

from skyglass_backend import crud
from skyglass_backend.models.item import Item, ItemCreate
from skyglass_backend.tests.utils.user import create_random_user
from skyglass_backend.tests.utils.utils import random_lower_string


def create_random_item(db_session: Session) -> Item:
    """Create random item for testing."""
    user = create_random_user(db_session)
    owner_id = user.id
    assert owner_id is not None
    title = random_lower_string()
    description = random_lower_string()
    item_in = ItemCreate(title=title, description=description)
    return crud.item.create_item(session=db_session, item_in=item_in, owner_id=owner_id)
