import sqlite3

DATABASE_NAME = "player_journal.db"

def get_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection

def initialize_database():
    connection = get_connection()

    try:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS journal_entries (
                entry_id INTEGER PRIMARY KEY AUTOINCREMENT,
                discord_user_id TEXT NOT NULL,
                discord_guild_id TEXT NOT NULL,
                campaign_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_journal_owner
            ON journal_entries (
                discord_user_id,
                discord_guild_id,
                campaign_id
            );
        """)

        connection.commit()

    finally:
        connection.close()

def create_entry(discord_user_id, discord_guild_id,
                 campaign_id, title, content):

    if not title.strip():
        raise ValueError("Title cannot be empty.")

    if not content.strip():
        raise ValueError("Content cannot be empty.")

    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO journal_entries (
                discord_user_id,
                discord_guild_id,
                campaign_id,
                title,
                content
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            discord_user_id,
            discord_guild_id,
            campaign_id,
            title.strip(),
            content.strip()
        ))

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()

def get_entry(entry_id, discord_user_id,
              discord_guild_id, campaign_id):

    connection = get_connection()

    try:
        cursor = connection.execute("""
            SELECT *
            FROM journal_entries
            WHERE entry_id = ?
                AND discord_user_id = ?
                AND discord_guild_id = ?
                AND campaign_id = ?
        """, (
            entry_id,
            discord_user_id,
            discord_guild_id,
            campaign_id
        ))

        entry = cursor.fetchone()

        return dict(entry) if entry else None

    finally:
        connection.close()

def get_entries(discord_user_id, discord_guild_id,
                campaign_id):

    connection = get_connection()

    try:
        cursor = connection.execute("""
            SELECT *
            FROM journal_entries
            WHERE discord_user_id = ?
                AND discord_guild_id = ?
                AND campaign_id = ?
            ORDER BY created_at DESC, entry_id DESC
        """, (
            discord_user_id,
            discord_guild_id,
            campaign_id
        ))

        return [dict(entry) for entry in cursor.fetchall()]

    finally:
        connection.close()

def update_entry(entry_id, discord_user_id,
                 discord_guild_id, campaign_id,
                 title=None, content=None):

    if title is None and content is None:
        raise ValueError("No updates provided.")

    if title is not None and not title.strip():
        raise ValueError("Title cannot be empty.")

    if content is not None and not content.strip():
        raise ValueError("Content cannot be empty.")

    connection = get_connection()

    try:
        cursor = connection.execute("""
            UPDATE journal_entries
            SET title = COALESCE(?, title),
                content = COALESCE(?, content),
                updated_at = CURRENT_TIMESTAMP
            WHERE entry_id = ?
                AND discord_user_id = ?
                AND discord_guild_id = ?
                AND campaign_id = ?
        """, (
            title.strip() if title is not None else None,
            content.strip() if content is not None else None,
            entry_id,
            discord_user_id,
            discord_guild_id,
            campaign_id
        ))

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()

def delete_entry(entry_id, discord_user_id,
                 discord_guild_id, campaign_id):

    connection = get_connection()

    try:
        cursor = connection.execute("""
            DELETE FROM journal_entries
            WHERE entry_id = ?
                AND discord_user_id = ?
                AND discord_guild_id = ?
                AND campaign_id = ?
        """, (
            entry_id,
            discord_user_id,
            discord_guild_id,
            campaign_id
        ))

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()
        
def search_entries(discord_user_id, discord_guild_id,
                   campaign_id, keyword):

    if not keyword.strip():
        raise ValueError("Search keyword cannot be empty.")

    keyword = keyword.strip()

    connection = get_connection()

    try:
        cursor = connection.execute("""
            SELECT *
            FROM journal_entries
            WHERE discord_user_id = ?
                AND discord_guild_id = ?
                AND campaign_id = ?
                AND (
                    INSTR(LOWER(title), LOWER(?)) > 0
                    OR INSTR(LOWER(content), LOWER(?)) > 0
                )
            ORDER BY created_at DESC, entry_id DESC
        """, (
            discord_user_id,
            discord_guild_id,
            campaign_id,
            keyword,
            keyword
        ))

        return [dict(entry) for entry in cursor.fetchall()]

    finally:
        connection.close()

if __name__ == "__main__":
    initialize_database()
    print("Player Journal database initialized successfully.")