from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

from src.database import SecretNote, utc_now


def test_health_check(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "deaddrop"
    assert "timestamp" in body


def test_frontend_pages_served(client):
    index_res = client.get("/")
    assert index_res.status_code == 200
    assert "DeadDrop" in index_res.text

    reveal_res = client.get("/s/ornek-id")
    assert reveal_res.status_code == 200
    assert "Gizli Not" in reveal_res.text


def test_create_secret_encrypts_content_in_db(client, db_session):
    plain = "super-gizli-sifre-987"
    res = client.post(
        "/api/secrets",
        json={"content": plain, "max_views": 1, "ttl_minutes": 30},
    )
    assert res.status_code == 201
    secret_id = res.json()["id"]

    db_session.expire_all()
    note = db_session.get(SecretNote, secret_id)
    assert note is not None
    assert note.encrypted_content != plain
    assert plain not in note.encrypted_content


def test_single_view_secret_reveal_and_destroy(client):
    create_res = client.post("/api/secrets", json={"content": "tek-seferlik"})
    assert create_res.status_code == 201
    secret_id = create_res.json()["id"]

    status_before = client.get(f"/api/secrets/{secret_id}/status")
    assert status_before.status_code == 200
    assert status_before.json()["available"] is True
    assert status_before.json()["remaining_views"] == 1

    first_reveal = client.post(f"/api/secrets/{secret_id}/reveal")
    assert first_reveal.status_code == 200
    assert first_reveal.json() == {
        "content": "tek-seferlik",
        "remaining_views": 0,
        "destroyed": True,
    }

    second_reveal = client.post(f"/api/secrets/{secret_id}/reveal")
    assert second_reveal.status_code == 410

    status_after = client.get(f"/api/secrets/{secret_id}/status")
    assert status_after.status_code == 410


def test_multi_view_secret_counts_down(client):
    create_res = client.post(
        "/api/secrets",
        json={"content": "iki-kullanimlik", "max_views": 2},
    )
    secret_id = create_res.json()["id"]

    first = client.post(f"/api/secrets/{secret_id}/reveal")
    assert first.status_code == 200
    assert first.json()["remaining_views"] == 1
    assert first.json()["destroyed"] is False

    second = client.post(f"/api/secrets/{secret_id}/reveal")
    assert second.status_code == 200
    assert second.json()["remaining_views"] == 0
    assert second.json()["destroyed"] is True

    third = client.post(f"/api/secrets/{secret_id}/reveal")
    assert third.status_code == 410


def test_passphrase_protection_enforced(client):
    create_res = client.post(
        "/api/secrets",
        json={"content": "kilitli-not", "passphrase": "dogru-sifre"},
    )
    assert create_res.status_code == 201
    data = create_res.json()
    assert data["requires_passphrase"] is True
    secret_id = data["id"]

    missing = client.post(f"/api/secrets/{secret_id}/reveal")
    assert missing.status_code == 403

    wrong = client.post(
        f"/api/secrets/{secret_id}/reveal",
        json={"passphrase": "yanlis-sifre"},
    )
    assert wrong.status_code == 403

    still_available = client.get(f"/api/secrets/{secret_id}/status")
    assert still_available.status_code == 200
    assert still_available.json()["remaining_views"] == 1

    ok = client.post(
        f"/api/secrets/{secret_id}/reveal",
        json={"passphrase": "dogru-sifre"},
    )
    assert ok.status_code == 200
    assert ok.json()["content"] == "kilitli-not"


def test_expired_secret_status_returns_410_and_deletes(client, db_session):
    create_res = client.post("/api/secrets", json={"content": "eski-not"})
    secret_id = create_res.json()["id"]

    note = db_session.get(SecretNote, secret_id)
    note.expires_at = utc_now() - timedelta(minutes=5)
    db_session.commit()

    res = client.get(f"/api/secrets/{secret_id}/status")
    assert res.status_code == 410

    db_session.expire_all()
    assert db_session.get(SecretNote, secret_id) is None


def test_expired_secret_reveal_returns_410_and_deletes(client, db_session):
    create_res = client.post("/api/secrets", json={"content": "suresi-dolan"})
    secret_id = create_res.json()["id"]

    note = db_session.get(SecretNote, secret_id)
    note.expires_at = utc_now() - timedelta(minutes=1)
    db_session.commit()

    res = client.post(f"/api/secrets/{secret_id}/reveal")
    assert res.status_code == 410

    db_session.expire_all()
    assert db_session.get(SecretNote, secret_id) is None


def test_nonexistent_secret_returns_410(client):
    assert client.get("/api/secrets/olmayan-id/status").status_code == 410
    assert client.post("/api/secrets/olmayan-id/reveal").status_code == 410


def test_validation_rejects_invalid_payload(client):
    assert client.post("/api/secrets", json={"content": ""}).status_code == 422
    assert (
        client.post("/api/secrets", json={"content": "x", "max_views": 0}).status_code
        == 422
    )
    assert (
        client.post(
            "/api/secrets", json={"content": "x", "ttl_minutes": 0}
        ).status_code
        == 422
    )


def test_stats_tracks_created_and_destroyed(client):
    initial = client.get("/api/stats").json()
    assert initial == {"total_created": 0, "total_destroyed": 0}

    secret_id = client.post("/api/secrets", json={"content": "sayac"}).json()["id"]
    after_create = client.get("/api/stats").json()
    assert after_create == {"total_created": 1, "total_destroyed": 0}

    client.post(f"/api/secrets/{secret_id}/reveal")
    after_destroy = client.get("/api/stats").json()
    assert after_destroy == {"total_created": 1, "total_destroyed": 1}


def test_concurrent_single_view(client):
    note = client.post("/api/secrets", json={"content": "once"}).json()
    start = Barrier(2, timeout=5)

    def reveal():
        start.wait()
        return client.post(f"/api/secrets/{note['id']}/reveal")

    with ThreadPoolExecutor(max_workers=2) as pool:
        requests = [pool.submit(reveal) for _ in range(2)]
        responses = [request.result() for request in requests]

    assert sorted(response.status_code for response in responses) == [200, 410]
    assert client.get("/api/stats").json()["total_destroyed"] == 1


def test_startup_removes_expired_notes_without_access(db_session):
    from fastapi.testclient import TestClient

    from src.main import app

    expired = SecretNote(encrypted_content="old", expires_at=utc_now() - timedelta(minutes=1))
    active = SecretNote(encrypted_content="new", expires_at=utc_now() + timedelta(minutes=1))
    db_session.add_all([expired, active])
    db_session.flush()
    expired_id, active_id = expired.id, active.id
    db_session.commit()

    with TestClient(app) as client:
        assert db_session.get(SecretNote, expired_id) is None
        assert db_session.get(SecretNote, active_id) is not None
        assert client.get("/api/stats").json()["total_destroyed"] == 1


def test_expiration_is_consistent_in_utc(client):
    note = client.post("/api/secrets", json={"content": "utc"}).json()
    status = client.get(f"/api/secrets/{note['id']}/status").json()
    assert note["expires_at"].endswith("+00:00")
    assert note["expires_at"] == status["expires_at"]
