from sqlalchemy import text


def test_app_starts_and_database_uses_utc(client, db):
    assert client.get("/openapi.json").status_code == 200
    assert db.scalar(text("SHOW timezone")).upper() == "UTC"
