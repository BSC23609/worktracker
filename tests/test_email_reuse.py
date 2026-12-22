"""Reusing an inactive user's email for another person (Master tab)."""
from sqlalchemy import func, select

from app.models import User
from tests.conftest import login_as


def _u(db, email):
    return db.scalar(select(User).where(func.lower(User.email) == email.lower()))


def test_create_blocks_email_of_active_user(client, db):
    login_as(client, db, "gourav@bharatsteels.in")
    r = client.post("/master/users/create",
                    data={"name": "New Person", "email": "ravi@bharatsteels.in"},
                    follow_redirects=False)
    assert r.status_code == 303 and "err=" in r.headers["location"]
    # ravi still owns it; no duplicate created
    assert db.scalar(select(func.count()).select_from(User)
                     .where(func.lower(User.email) == "ravi@bharatsteels.in")) == 1


def test_create_reuses_inactive_users_email(client, db):
    login_as(client, db, "gourav@bharatsteels.in")
    ravi = _u(db, "ravi@bharatsteels.in")
    ravi.active = False
    db.commit()
    r = client.post("/master/users/create",
                    data={"name": "Replacement", "email": "ravi@bharatsteels.in"},
                    follow_redirects=False)
    assert r.status_code == 303 and "ok=" in r.headers["location"]
    db.expire_all()
    # email moved to the new person; old (inactive) holder freed
    assert _u(db, "ravi@bharatsteels.in").name == "Replacement"
    assert db.get(User, ravi.id).email is None


def test_update_moves_inactive_email_to_existing_person(client, db):
    login_as(client, db, "gourav@bharatsteels.in")
    ravi = _u(db, "ravi@bharatsteels.in")
    priya = _u(db, "priya@bharatsteels.in")
    ravi.active = False
    db.commit()
    # give Priya Ravi's (now inactive) email via her edit row
    r = client.post(f"/master/users/{priya.id}/update",
                    data={"name": "Priya", "email": "ravi@bharatsteels.in",
                          "role": "user", "active": "on"}, follow_redirects=False)
    assert r.status_code == 303 and "ok=" in r.headers["location"]
    db.expire_all()
    assert db.get(User, priya.id).email == "ravi@bharatsteels.in"
    assert db.get(User, ravi.id).email is None


def test_update_blocks_email_of_active_user(client, db):
    login_as(client, db, "gourav@bharatsteels.in")
    priya = _u(db, "priya@bharatsteels.in")
    r = client.post(f"/master/users/{priya.id}/update",
                    data={"name": "Priya", "email": "ravi@bharatsteels.in",
                          "role": "user", "active": "on"}, follow_redirects=False)
    assert r.status_code == 303 and "err=" in r.headers["location"]
    db.expire_all()
    assert db.get(User, priya.id).email == "priya@bharatsteels.in"  # unchanged
