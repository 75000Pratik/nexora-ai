from unittest.mock import Mock

import pytest

from app.repositories.user_repository import UserRepository
from app.models.user import User


def test_create_rolls_back_when_commit_fails():
    db = Mock()
    db.commit.side_effect = RuntimeError("Database commit failed")

    repository = UserRepository(db)

    with pytest.raises(RuntimeError, match="Database commit failed"):
        repository.create(
            email="test@example.com",
            password_hash="hashed-password",
        )

    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.rollback.assert_called_once()
    db.refresh.assert_not_called()


def test_create_successfully():
    db = Mock()
    repository = UserRepository(db)

    user = repository.create(
        email="test@example.com",
        password_hash="hashed-password",
    )

    assert user.email == "test@example.com"
    assert user.password_hash == "hashed-password"

    db.add.assert_called_once_with(user)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(user)
    db.rollback.assert_not_called()


def test_get_by_email():
    db = Mock()
    expected_user = Mock()
    db.scalar.return_value = expected_user

    repository = UserRepository(db)

    result = repository.get_by_email("test@example.com")

    assert result is expected_user
    db.scalar.assert_called_once()


from uuid import uuid4


def test_get_by_id():
    db = Mock()
    expected_user = Mock()
    user_id = uuid4()

    db.get.return_value = expected_user

    repository = UserRepository(db)

    result = repository.get_by_id(user_id)

    assert result is expected_user
    db.get.assert_called_once_with(User, user_id)