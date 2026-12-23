from unittest.mock import Mock

from app.services.auth_service import AuthService


def test_login_returns_none_when_user_does_not_exist():
    service = AuthService.__new__(AuthService)
    service.user_repository = Mock()
    service.user_repository.get_by_email.return_value = None

    result = service.login(
        email="missing@example.com",
        password="Password123!",
    )

    assert result is None
    service.user_repository.get_by_email.assert_called_once_with(
        "missing@example.com"
    )


def test_login_returns_none_when_user_is_inactive():
    user = Mock()
    user.is_active = False

    service = AuthService.__new__(AuthService)
    service.user_repository = Mock()
    service.user_repository.get_by_email.return_value = user

    result = service.login(
        email="inactive@example.com",
        password="Password123!",
    )

    assert result is None
    service.user_repository.get_by_email.assert_called_once_with(
        "inactive@example.com"
    )


def test_get_user_returns_none_for_invalid_uuid():
    service = AuthService.__new__(AuthService)
    service.user_repository = Mock()

    result = service.get_user("invalid-uuid")

    assert result is None
    service.user_repository.get_by_id.assert_not_called()