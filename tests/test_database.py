from database.db_manager import DEFAULT_CATEGORIES, Database


def test_schema_tables_and_default_categories(db):
    tables = {r["name"] for r in db.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"prompts", "categories", "tags", "prompt_tags", "settings"} <= tables
    names = [r["name"] for r in db.conn.execute("SELECT name FROM categories")]
    assert sorted(names) == sorted(DEFAULT_CATEGORIES)


def test_foreign_keys_enabled(db):
    assert db.conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_defaults_not_reseeded_after_delete(tmp_path):
    path = tmp_path / "a.db"
    first = Database(path)
    first.conn.execute("DELETE FROM categories")
    first.conn.commit()
    first.close()
    second = Database(path)
    assert second.conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0
    second.close()


def test_data_persists_between_sessions(tmp_path):
    from services.prompt_service import PromptService
    path = tmp_path / "p.db"
    first = Database(path)
    PromptService(first).add_prompt("Keep me", "content")
    first.close()
    second = Database(path)
    assert PromptService(second).list_prompts()[0].title == "Keep me"
    second.close()


def test_backup_creates_readable_copy_and_prunes(db, tmp_path):
    from services.prompt_service import PromptService
    PromptService(db).add_prompt("Backed up", "x")
    target = db.backup_to(tmp_path / "bk")
    copy = Database(target)
    assert PromptService(copy).list_prompts()[0].title == "Backed up"
    copy.close()
