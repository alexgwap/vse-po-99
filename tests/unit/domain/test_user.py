from datetime import UTC, datetime

import pytest

from vse_po_99.domain.access import Role
from vse_po_99.domain.errors import RuleError

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("verified", "blocked", "version", "sid", "granted"),
    [
        (True, False, 7, "new", True),
        (True, False, 6, "retained", True),
        (True, False, 6, "other", False),
        (False, False, 7, "new", False),
        (True, True, 6, "retained", False),
    ],
)
def test_access_version_and_retained_session(
    user_factory, verified, blocked, version, sid, granted
):
    user = user_factory.build(
        is_verified=verified,
        blocked=blocked,
        access_version=7,
        retained_session_id="retained",
    )
    assert user.accepts_session(sid, version) is granted
    assert user.login_credential == f"7:{user.password_hash}"


@pytest.mark.parametrize("role", list(Role))
def test_role_guards(user_factory, role):
    user = user_factory.build(role=role)
    assert user.login_credential == user.password_hash
    if role == Role.CUSTOMER:
        with pytest.raises(RuleError, match=r"^staff_required$"):
            user.require_staff()
    else:
        assert user.require_staff() == user.id
    if role == Role.ADMIN:
        assert user.require_admin() == user.id
    else:
        with pytest.raises(RuleError, match=r"^admin_required$"):
            user.require_admin()


@pytest.mark.parametrize(
    ("role", "blocked"), [(Role.CUSTOMER, False), (Role.ADMIN, True)]
)
def test_last_admin_can_only_be_removed_if_another_is_active(
    user_factory, role, blocked
):
    admin = user_factory.build(role=Role.ADMIN)
    with pytest.raises(RuleError, match=r"^last_admin$"):
        admin.change_access(role=role, blocked=blocked, another_active_admin=False)
    assert admin.is_active_admin
    updated = admin.change_access(role=role, blocked=blocked, another_active_admin=True)
    assert updated.role == role
    assert updated.blocked is blocked
    assert not updated.is_active_admin


def test_delete_account_removes_credentials_and_is_idempotent(user_factory):
    user = user_factory.build(access_version=7, retained_session_id="old")
    at = datetime.now(UTC)

    deleted = user.delete_account(at, another_active_admin=False)

    assert deleted.id == user.id
    assert deleted.email == f"{user.id}@deleted.invalid"
    assert (deleted.first_name, deleted.last_name, deleted.phone) == ("", "", None)
    assert not deleted.password_hash
    assert not deleted.is_verified
    assert deleted.blocked
    assert deleted.access_version == 8
    assert deleted.retained_session_id is None
    assert deleted.deleted_at == at
    assert not deleted.accepts_session("old", 7)
    assert not deleted.accepts_session("new", 8)
    assert (
        deleted.delete_account(datetime.now(UTC), another_active_admin=False) is deleted
    )
    with pytest.raises(RuleError, match=r"^not_found$"):
        deleted.change_access(role=user.role, blocked=False, another_active_admin=False)


def test_delete_account_preserves_last_admin(user_factory):
    admin = user_factory.build(role=Role.ADMIN)
    at = datetime.now(UTC)

    with pytest.raises(RuleError, match=r"^last_admin$"):
        admin.delete_account(at, another_active_admin=False)

    deleted = admin.delete_account(at, another_active_admin=True)
    assert deleted.role is Role.ADMIN
    assert not deleted.is_active_admin
