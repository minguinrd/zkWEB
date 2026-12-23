import pytest

from app.device import DeviceError, InvalidUser, UserExists, UserNotFound


def find(fake, user_id):
    return next(u for u in fake.get_users() if u.user_id == user_id)


def test_list_shows_role_pin_and_fingers(k20):
    ana, luis, _ = k20.list_users()
    assert (ana["is_admin"], ana["has_pin"], ana["fingers"]) == (True, False, [0, 1])
    assert (luis["is_admin"], luis["has_pin"], luis["fingers"]) == (False, True, [6])


def test_pin_never_listed(k20):
    assert all("password" not in u and "pin" not in u for u in k20.list_users())


def test_create_uses_a_free_slot(k20, fake):
    k20.create_user("50", name="Eva", card=99, pin="12", is_admin=True)
    eva = find(fake, "50")
    assert (eva.uid, eva.name, eva.card, eva.password, eva.privilege) == (4, "Eva", 99, "12", 14)


def test_update_without_pin_keeps_pin_and_group(k20, fake):
    fake.set_user(uid=1, name="Ana", password="1234", group_id="2", user_id="1")
    k20.update_user("1", name="Ana B", card=0, pin=None, is_admin=False)
    user = find(fake, "1")
    assert (user.name, user.password, user.group_id) == ("Ana B", "1234", "2")


def test_empty_pin_removes_it(k20, fake):
    k20.update_user("2", name="Luis", card=0, pin="", is_admin=False)
    assert find(fake, "2").password == ""


def test_name_limit_is_bytes(k20):
    with pytest.raises(InvalidUser):
        k20.create_user("50", name="ñ" * 13, card=0, pin="", is_admin=False)


def test_small_format_limits(k20, fake):
    fake.user_packet_size = 28
    with pytest.raises(InvalidUser):
        k20.create_user("50", name="Ana", card=0, pin="123456", is_admin=False)


def test_duplicate_id_rejected(k20):
    with pytest.raises(UserExists):
        k20.create_user("1", name="Copy", card=0, pin="", is_admin=False)


def test_update_missing_user(k20):
    with pytest.raises(UserNotFound):
        k20.update_user("999", name="X", card=0, pin=None, is_admin=False)


def test_delete_user(k20, fake):
    k20.delete_user("2")
    assert [u.user_id for u in fake.get_users()] == ["1", "3"]


def test_delete_missing_user(k20):
    with pytest.raises(UserNotFound):
        k20.delete_user("999")


def test_unreadable_user_list_never_overwrites_someone(k20, fake, monkeypatch):
    # pyzk returns [] on a bad reply, while conn.users still holds the real count.
    before = list(fake.get_users())
    fake.next_uid = 1
    monkeypatch.setattr(fake, "get_users", lambda: [])
    with pytest.raises(DeviceError, match="0 of 3"):
        k20.create_user("50", name="Eva", card=0, pin="", is_admin=False)
    assert fake._users == before


def test_roles_the_app_cannot_keep_are_flagged(k20, fake):
    fake._users[2].privilege = 2  # enroller
    assert [u["other_role"] for u in k20.list_users()] == [False, False, True]
