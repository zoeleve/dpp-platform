"""Sign up is closed unless switched on, and then gives read-only accounts only."""
import pytest
from fastapi import HTTPException

from app.configs.config import settings
from app.configs.roles import Role, UserSubRole
from app.models.user import User
from app.routers.user import create_user, update_user
from app.schemas.user import UserUpdate


class FakeSession:
    def __init__(self, user=None):
        self.user = user

    async def get(self, *args):
        return self.user

    async def execute(self, statement):
        class Result:
            def scalar_one_or_none(self):
                return None
        return Result()

    def add(self, user):
        self.user = user

    async def commit(self):
        pass

    async def refresh(self, user):
        pass


def account(role=Role.VIEWER, id=1):
    return User(id=id, username="u", email="u@example.com", role=role.value, subrole=None)


async def register(role):
    return await create_user(username="new", email="new@example.com", full_name=None,
                             password="test-only", role=role, db=FakeSession())


@pytest.fixture
def open_signup(monkeypatch):
    monkeypatch.setattr(settings, "ALLOW_PUBLIC_SIGNUP", True)


async def test_sign_up_is_closed_by_default():
    with pytest.raises(HTTPException) as error:
        await register(Role.VIEWER)
    assert error.value.status_code == 403


async def test_sign_up_creates_a_viewer(open_signup):
    assert (await register(Role.VIEWER)).role == Role.VIEWER


@pytest.mark.parametrize("role", [Role.USER, Role.ADMIN])
async def test_sign_up_refuses_other_roles(role, open_signup):
    with pytest.raises(HTTPException) as error:
        await register(role)
    assert error.value.status_code == 403


@pytest.mark.parametrize("change", [{"role": Role.USER}, {"role": Role.ADMIN},
                                    {"subrole": UserSubRole.MANUFACTURER}])
async def test_user_cannot_change_own_permissions(change):
    user = account()
    with pytest.raises(HTTPException) as error:
        await update_user(1, UserUpdate(**change), db=FakeSession(user), current_user=user)
    assert error.value.status_code == 403


async def test_user_can_edit_own_profile():
    user = account()
    await update_user(1, UserUpdate(full_name="Name", role=Role.VIEWER), db=FakeSession(user), current_user=user)
    assert user.full_name == "Name"


async def test_admin_can_grant_a_role():
    user = account()
    await update_user(1, UserUpdate(role=Role.USER), db=FakeSession(user), current_user=account(Role.ADMIN, id=2))
    assert user.role == Role.USER
