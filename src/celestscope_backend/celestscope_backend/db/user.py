"""User CRUD operations."""

from datetime import UTC, datetime, timedelta

from sqlmodel import Session, select

from celestscope_backend.core.config import settings
from celestscope_backend.core.security import get_password_hash, verify_password
from celestscope_backend.models.user import User, UserCreate, UserUpdate


class AccountLockedError(Exception):
    """Raised when account is locked due to too many failed login attempts."""

    def __init__(self, locked_until: datetime) -> None:
        """Initialize with the lockout expiration time."""
        self.locked_until = locked_until
        super().__init__(f"Account locked until {locked_until}")


def create_user(*, session: Session, user_create: UserCreate) -> User:
    """Create a new user."""
    db_obj = User.model_validate(
        user_create,
        update={"hashed_password": get_password_hash(user_create.password)},
    )
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def update_user(*, session: Session, db_user: User, user_in: UserUpdate) -> User:
    """Update a user."""
    user_data = user_in.model_dump(exclude_unset=True)
    extra_data: dict[str, str] = {}
    if "password" in user_data:
        password = user_data["password"]
        hashed_password = get_password_hash(password)
        extra_data["hashed_password"] = hashed_password
    db_user.sqlmodel_update(user_data, update=extra_data)
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    return db_user


def get_user_by_email(*, session: Session, email: str) -> User | None:
    """Get a user by email."""
    statement = select(User).where(User.email == email)
    return session.exec(statement).first()


def is_account_locked(user: User) -> bool:
    """Check if account is currently locked."""
    if user.locked_until is None:
        return False
    return datetime.now(UTC) < user.locked_until


def record_failed_login(*, session: Session, user: User) -> None:
    """Record a failed login attempt and lock account if threshold reached."""
    user.failed_login_attempts += 1
    if user.failed_login_attempts >= settings.ACCOUNT_LOCKOUT_THRESHOLD:
        user.locked_until = datetime.now(UTC) + timedelta(
            minutes=settings.ACCOUNT_LOCKOUT_DURATION_MINUTES
        )
    session.add(user)
    session.commit()


def reset_failed_login_attempts(*, session: Session, user: User) -> None:
    """Reset failed login attempts after successful login."""
    if user.failed_login_attempts > 0 or user.locked_until is not None:
        user.failed_login_attempts = 0
        user.locked_until = None
        session.add(user)
        session.commit()


def authenticate(*, session: Session, email: str, password: str) -> User | None:
    """Authenticate a user. Raises AccountLockedError if account is locked."""
    db_user = get_user_by_email(session=session, email=email)
    if not db_user:
        return None
    if is_account_locked(db_user):
        raise AccountLockedError(db_user.locked_until)  # type: ignore[arg-type]
    if not verify_password(password, db_user.hashed_password):
        record_failed_login(session=session, user=db_user)
        return None
    reset_failed_login_attempts(session=session, user=db_user)
    return db_user
