"""All prompt, category, tag and settings operations (parameterized SQL only)."""
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from database.db_manager import Database, now_iso
from models.category import Category
from models.prompt import Prompt

MAX_TITLE = 200
MAX_DESCRIPTION = 1000
MAX_CONTENT = 100_000
MAX_CATEGORY = 60
MAX_TAG = 40
SORTS = {
    "Recently updated": "p.updated_at DESC, p.id DESC",
    "Recently created": "p.created_at DESC, p.id DESC",
    "Alphabetical": "p.title COLLATE NOCASE ASC",
}
_SEP = "\x1f"


class ValidationError(ValueError):
    """Raised for invalid user input; the message is safe to show to the user."""


def _like(term: str) -> str:
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def parse_tags(raw) -> List[str]:
    items = raw.split(",") if isinstance(raw, str) else list(raw or [])
    seen, tags = set(), []
    for item in items:
        tag = str(item).strip().lstrip("#").strip()
        if not tag or tag.lower() in seen:
            continue
        if len(tag) > MAX_TAG:
            raise ValidationError(f"Tag '{tag[:15]}…' is longer than {MAX_TAG} characters.")
        seen.add(tag.lower())
        tags.append(tag)
    return tags


class PromptService:
    def __init__(self, db: Database):
        self.db = db

    # ------------------------------------------------------------------ prompts
    _SELECT = (
        "SELECT p.*, c.name AS category_name, "
        "(SELECT group_concat(t.name, char(31)) FROM prompt_tags pt "
        " JOIN tags t ON t.id = pt.tag_id WHERE pt.prompt_id = p.id) AS tag_names "
        "FROM prompts p LEFT JOIN categories c ON c.id = p.category_id "
    )

    @staticmethod
    def _to_prompt(row: sqlite3.Row) -> Prompt:
        return Prompt(
            id=row["id"], title=row["title"], content=row["content"],
            description=row["description"], category_id=row["category_id"],
            category_name=row["category_name"] or "Uncategorized",
            is_favorite=bool(row["is_favorite"]), created_at=row["created_at"],
            updated_at=row["updated_at"], last_used_at=row["last_used_at"],
            tags=(row["tag_names"].split(_SEP) if row["tag_names"] else []),
        )

    @staticmethod
    def _validate(title: str, content: str, description: str):
        title, content, description = (title or "").strip(), (content or "").strip(), (description or "").strip()
        if not title:
            raise ValidationError("Please enter a title.")
        if not content:
            raise ValidationError("Please enter the prompt content.")
        if len(title) > MAX_TITLE:
            raise ValidationError(f"Title must be {MAX_TITLE} characters or fewer.")
        if len(description) > MAX_DESCRIPTION:
            raise ValidationError(f"Description must be {MAX_DESCRIPTION} characters or fewer.")
        if len(content) > MAX_CONTENT:
            raise ValidationError(f"Prompt content must be {MAX_CONTENT:,} characters or fewer.")
        return title, content, description

    def _set_tags(self, prompt_id: int, tags: List[str]) -> None:
        conn = self.db.conn
        conn.execute("DELETE FROM prompt_tags WHERE prompt_id = ?", (prompt_id,))
        for tag in tags:
            conn.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (tag,))
            tag_id = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()["id"]
            conn.execute("INSERT OR IGNORE INTO prompt_tags (prompt_id, tag_id) VALUES (?, ?)", (prompt_id, tag_id))
        conn.execute("DELETE FROM tags WHERE id NOT IN (SELECT tag_id FROM prompt_tags)")

    def add_prompt(self, title, content, description="", category_id=None, tags=None,
                   is_favorite=False, created_at=None, updated_at=None) -> Prompt:
        title, content, description = self._validate(title, content, description)
        tag_list = parse_tags(tags)
        stamp = now_iso()
        with self.db.transaction() as conn:
            cur = conn.execute(
                "INSERT INTO prompts (title, description, content, category_id, is_favorite, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (title, description, content, category_id, int(bool(is_favorite)),
                 created_at or stamp, updated_at or created_at or stamp),
            )
            self._set_tags(cur.lastrowid, tag_list)
        return self.get_prompt(cur.lastrowid)

    def update_prompt(self, prompt_id, title, content, description="", category_id=None,
                      tags=None, is_favorite=None) -> Prompt:
        title, content, description = self._validate(title, content, description)
        tag_list = parse_tags(tags)
        with self.db.transaction() as conn:
            cur = conn.execute(
                "UPDATE prompts SET title=?, description=?, content=?, category_id=?, updated_at=? WHERE id=?",
                (title, description, content, category_id, now_iso(), prompt_id),
            )
            if cur.rowcount == 0:
                raise ValidationError("This prompt no longer exists.")
            if is_favorite is not None:
                conn.execute("UPDATE prompts SET is_favorite=? WHERE id=?", (int(bool(is_favorite)), prompt_id))
            self._set_tags(prompt_id, tag_list)
        return self.get_prompt(prompt_id)

    def delete_prompt(self, prompt_id: int) -> None:
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM prompts WHERE id = ?", (prompt_id,))
            conn.execute("DELETE FROM tags WHERE id NOT IN (SELECT tag_id FROM prompt_tags)")

    def get_prompt(self, prompt_id: int) -> Optional[Prompt]:
        row = self.db.conn.execute(self._SELECT + "WHERE p.id = ?", (prompt_id,)).fetchone()
        return self._to_prompt(row) if row else None

    def toggle_favorite(self, prompt_id: int) -> bool:
        with self.db.transaction() as conn:
            conn.execute("UPDATE prompts SET is_favorite = 1 - is_favorite WHERE id = ?", (prompt_id,))
        prompt = self.get_prompt(prompt_id)
        return bool(prompt and prompt.is_favorite)

    def mark_used(self, prompt_id: int) -> None:
        with self.db.transaction() as conn:
            conn.execute("UPDATE prompts SET last_used_at = ? WHERE id = ?", (now_iso(), prompt_id))

    def list_prompts(self, search: str = "", category_id: Optional[int] = None,
                     favorites_only: bool = False, recently_used: bool = False,
                     sort: str = "Recently updated", limit: Optional[int] = None) -> List[Prompt]:
        where, params = [], []
        for term in (search or "").split():
            like = _like(term)
            where.append(
                "(p.title LIKE ? ESCAPE '\\' OR p.description LIKE ? ESCAPE '\\' OR p.content LIKE ? ESCAPE '\\' "
                "OR c.name LIKE ? ESCAPE '\\' OR EXISTS (SELECT 1 FROM prompt_tags pt JOIN tags t ON t.id = pt.tag_id "
                "WHERE pt.prompt_id = p.id AND t.name LIKE ? ESCAPE '\\'))"
            )
            params += [like] * 5
        if category_id is not None:
            where.append("p.category_id = ?")
            params.append(category_id)
        if favorites_only:
            where.append("p.is_favorite = 1")
        if recently_used:
            where.append("p.last_used_at IS NOT NULL")
            order = "p.last_used_at DESC, p.id DESC"
        else:
            order = SORTS.get(sort, SORTS["Recently updated"])
        sql = self._SELECT + (("WHERE " + " AND ".join(where) + " ") if where else "") + "ORDER BY " + order
        if limit:
            sql += " LIMIT ?"
            params.append(int(limit))
        return [self._to_prompt(r) for r in self.db.conn.execute(sql, params).fetchall()]

    def find_duplicate(self, title: str, content: str) -> Optional[int]:
        row = self.db.conn.execute(
            "SELECT id FROM prompts WHERE title = ? COLLATE NOCASE AND content = ?",
            (title.strip(), content.strip()),
        ).fetchone()
        return row["id"] if row else None

    def stats(self) -> Dict[str, int]:
        c = self.db.conn
        week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
        return {
            "total": c.execute("SELECT COUNT(*) FROM prompts").fetchone()[0],
            "favorites": c.execute("SELECT COUNT(*) FROM prompts WHERE is_favorite = 1").fetchone()[0],
            "categories": c.execute("SELECT COUNT(*) FROM categories").fetchone()[0],
            "used_week": c.execute("SELECT COUNT(*) FROM prompts WHERE last_used_at >= ?", (week_ago,)).fetchone()[0],
        }

    # --------------------------------------------------------------- categories
    def list_categories(self) -> List[Category]:
        rows = self.db.conn.execute(
            "SELECT c.id, c.name, COUNT(p.id) AS n FROM categories c "
            "LEFT JOIN prompts p ON p.category_id = c.id GROUP BY c.id ORDER BY c.name COLLATE NOCASE"
        ).fetchall()
        return [Category(r["id"], r["name"], r["n"]) for r in rows]

    @staticmethod
    def _clean_category(name: str) -> str:
        name = (name or "").strip()
        if not name:
            raise ValidationError("Category name cannot be empty.")
        if len(name) > MAX_CATEGORY:
            raise ValidationError(f"Category name must be {MAX_CATEGORY} characters or fewer.")
        return name

    def add_category(self, name: str) -> Category:
        name = self._clean_category(name)
        try:
            with self.db.transaction() as conn:
                cur = conn.execute("INSERT INTO categories (name, created_at) VALUES (?, ?)", (name, now_iso()))
        except sqlite3.IntegrityError:
            raise ValidationError(f"A category named '{name}' already exists.")
        return Category(cur.lastrowid, name, 0)

    def get_or_create_category(self, name: str) -> int:
        name = self._clean_category(name)
        row = self.db.conn.execute("SELECT id FROM categories WHERE name = ?", (name,)).fetchone()
        return row["id"] if row else self.add_category(name).id

    def rename_category(self, category_id: int, new_name: str) -> None:
        new_name = self._clean_category(new_name)
        try:
            with self.db.transaction() as conn:
                conn.execute("UPDATE categories SET name = ? WHERE id = ?", (new_name, category_id))
        except sqlite3.IntegrityError:
            raise ValidationError(f"A category named '{new_name}' already exists.")

    def delete_category(self, category_id: int) -> None:
        """Prompts in the category are kept and become 'Uncategorized'."""
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))

    # ----------------------------------------------------------------- settings
    def get_setting(self, key: str, default: str = "") -> str:
        row = self.db.conn.execute("SELECT setting_value FROM settings WHERE setting_key = ?", (key,)).fetchone()
        return row["setting_value"] if row and row["setting_value"] is not None else default

    def set_setting(self, key: str, value: str) -> None:
        with self.db.transaction() as conn:
            conn.execute(
                "INSERT INTO settings (setting_key, setting_value) VALUES (?, ?) "
                "ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value",
                (key, str(value)),
            )
