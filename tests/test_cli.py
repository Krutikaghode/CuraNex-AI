from sqlalchemy.orm import sessionmaker

from app import cli
from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.session import build_engine
from app.services import users


def _use_temp_db(tmp_path, monkeypatch):
    engine = build_engine(f"sqlite:///{tmp_path / 'cli.db'}")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(cli, "SessionLocal", session)
    return session


def test_create_list_and_reset_password(tmp_path, monkeypatch, capsys):
    session = _use_temp_db(tmp_path, monkeypatch)
    answers = iter(["First-pass-123", "First-pass-123", "Second-pass-456", "Second-pass-456"])
    monkeypatch.setattr(cli.getpass, "getpass", lambda _prompt: next(answers))

    assert (
        cli.main(["create-user", "--email", "Me@Example.com", "--name", "Me", "--role", "admin"])
        == 0
    )
    assert cli.main(["list-users"]) == 0
    assert "me@example.com" in capsys.readouterr().out

    assert cli.main(["reset-password", "--email", "me@example.com"]) == 0
    with session() as db:
        assert users.authenticate(db, "me@example.com", "Second-pass-456") is not None
        assert users.authenticate(db, "me@example.com", "First-pass-123") is None


def test_reset_password_unknown_user(tmp_path, monkeypatch):
    _use_temp_db(tmp_path, monkeypatch)
    monkeypatch.setattr(cli.getpass, "getpass", lambda _prompt: "Some-pass-123")
    assert cli.main(["reset-password", "--email", "nobody@example.com"]) == 1


def test_short_password_rejected(tmp_path, monkeypatch):
    _use_temp_db(tmp_path, monkeypatch)
    monkeypatch.setattr(cli.getpass, "getpass", lambda _prompt: "short")
    assert cli.main(["reset-password", "--email", "x@example.com"]) == 1
    assert cli.main(["create-user", "--email", "x@example.com", "--name", "X"]) == 1
