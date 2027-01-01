from configurator.configdb import ConfigDB


def test_changes_survive_a_power_cut(tmp_path):
    """3 is EXTRA: the journal's removal is written out as well."""
    db = ConfigDB(str(tmp_path / "config.sqlite"))
    conn = db._connect()
    try:
        assert conn.execute("PRAGMA synchronous").fetchone()[0] == 3
    finally:
        conn.close()
    assert db.set("a", "1")
    assert db.get("a") == "1"
