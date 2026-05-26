from __future__ import annotations

import argparse
import json
import re
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "forum.db"
UPLOAD_DIR = ROOT / "uploads"
DATE_PREFIX = re.compile(r"^(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})-")


def ensure_image_paths_column(conn: sqlite3.Connection, table: str) -> None:
    columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if "image_paths" not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN image_paths TEXT NOT NULL DEFAULT '[]'")


def infer_date_parts(image_name: str, created_at: str) -> tuple[str, str, str]:
    match = DATE_PREFIX.match(Path(image_name).name)
    if match:
        return match.group("year"), match.group("month"), match.group("day")
    created_prefix = (created_at or "").strip()[:10]
    if re.match(r"^\d{4}-\d{2}-\d{2}$", created_prefix):
        year, month, day = created_prefix.split("-")
        return year, month, day
    return "legacy", "unknown", "unknown"


def target_relative_path(scope: str, image_name: str, created_at: str) -> str:
    year, month, day = infer_date_parts(image_name, created_at)
    return str(Path(scope) / year / month / day / Path(image_name).name)


def migrate_table(conn: sqlite3.Connection, table: str, scope: str, dry_run: bool) -> tuple[int, int]:
    rows = conn.execute(
        f"""
        SELECT id, image_path, image_paths, created_at
        FROM {table}
        WHERE image_path != ''
        """
    ).fetchall()
    migrated = 0
    skipped = 0
    for row in rows:
        record_id = int(row["id"])
        current_path = str(row["image_path"]).strip()
        raw_image_paths = str(row["image_paths"] or "").strip()
        if not current_path:
            skipped += 1
            continue

        try:
            parsed_paths = json.loads(raw_image_paths) if raw_image_paths else []
        except json.JSONDecodeError:
            parsed_paths = []
        if not isinstance(parsed_paths, list):
            parsed_paths = []
        normalized_paths = [str(item).strip() for item in parsed_paths if str(item).strip()]
        if not normalized_paths:
            normalized_paths = [current_path]

        needs_migration = any("/" not in path for path in normalized_paths)
        if not needs_migration:
            skipped += 1
            continue

        source = (UPLOAD_DIR / current_path).resolve()
        if not source.is_file():
            print(f"[skip] {table}:{record_id} missing file: {current_path}")
            skipped += 1
            continue

        replacements: list[tuple[str, str]] = []
        for image_path in normalized_paths:
            if "/" in image_path:
                replacements.append((image_path, image_path))
                continue
            next_rel = target_relative_path(scope, image_path, str(row["created_at"] or ""))
            replacements.append((image_path, next_rel))

        for old_rel, new_rel in replacements:
            if old_rel == new_rel:
                continue
            source = (UPLOAD_DIR / old_rel).resolve()
            destination = (UPLOAD_DIR / new_rel).resolve()
            if not source.is_file():
                print(f"[skip] {table}:{record_id} missing file: {old_rel}")
                skipped += 1
                break
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                print(f"[skip] {table}:{record_id} target exists: {new_rel}")
                skipped += 1
                break
        else:
            next_paths = [new_rel for _, new_rel in replacements]
            if not dry_run:
                for old_rel, new_rel in replacements:
                    if old_rel == new_rel:
                        continue
                    (UPLOAD_DIR / old_rel).resolve().rename((UPLOAD_DIR / new_rel).resolve())
                conn.execute(
                    f"UPDATE {table} SET image_path = ?, image_paths = ? WHERE id = ?",
                    (next_paths[0], json.dumps(next_paths, ensure_ascii=False), record_id),
                )
            print(f"[move] {table}:{record_id} {normalized_paths} -> {next_paths}")
            migrated += 1
    return migrated, skipped


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate legacy flat uploads into scoped/date-based folders.")
    parser.add_argument("--dry-run", action="store_true", help="Preview the migration without changing files or database rows.")
    args = parser.parse_args()

    if not DB_PATH.is_file():
        raise SystemExit(f"Database not found: {DB_PATH}")
    if not UPLOAD_DIR.is_dir():
        raise SystemExit(f"Upload directory not found: {UPLOAD_DIR}")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        total_migrated = 0
        total_skipped = 0
        for table, scope in (("posts", "posts"), ("comments", "comments")):
            ensure_image_paths_column(conn, table)
            migrated, skipped = migrate_table(conn, table, scope, args.dry_run)
            total_migrated += migrated
            total_skipped += skipped
        if args.dry_run:
            conn.rollback()
            print(f"[dry-run] migrated={total_migrated} skipped={total_skipped}")
        else:
            conn.commit()
            print(f"[done] migrated={total_migrated} skipped={total_skipped}")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
