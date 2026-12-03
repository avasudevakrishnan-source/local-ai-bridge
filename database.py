
import sqlite3
from pathlib import Path

# Store the database beside this Python file
DB_PATH = Path(__file__).with_name("localai.db")


def initialize_database():

    connection = sqlite3.connect(DB_PATH)

    connection.execute("PRAGMA foreign_keys = ON")

    connection.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            model TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,

            FOREIGN KEY (conversation_id)
                REFERENCES conversations(id)
                ON DELETE CASCADE
        )
    """)
    # Add provider column to existing databases if missing
    columns = connection.execute(
        "PRAGMA table_info(conversations)"
    ).fetchall()

    column_names = [column[1] for column in columns]

    if "provider" not in column_names:
        connection.execute("""
            ALTER TABLE conversations
            ADD COLUMN provider TEXT NOT NULL DEFAULT 'lm_studio'
        """)
    connection.commit()
    connection.close()

def get_connection():

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection

def create_conversation(conversation_id, title, provider, model, created_at):

    connection = get_connection()

    connection.execute("""
        INSERT INTO conversations (
            id,
            title,
            provider,
            model,
            created_at,
            updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        conversation_id,
        title,
        provider,
        model,
        created_at,
        created_at
    ))

    connection.commit()
    connection.close()
def update_conversation_title(conversation_id, title):

    connection = get_connection()

    connection.execute("""
        UPDATE conversations
        SET title = ?
        WHERE id = ?
    """, (title, conversation_id))

    connection.commit()
    connection.close()




def list_conversations():

    connection = get_connection()

    conversations = connection.execute("""
        SELECT
            c.*,
            COUNT(m.id) AS message_count
        FROM conversations c
        LEFT JOIN messages m
            ON c.id = m.conversation_id
        GROUP BY c.id
        ORDER BY c.updated_at DESC
    """).fetchall()

    connection.close()

    return [dict(row) for row in conversations]


def get_conversation(conversation_id):

    connection = get_connection()

    conversation = connection.execute("""
        SELECT * FROM conversations
        WHERE id = ?
    """, (conversation_id,)).fetchone()

    if conversation is None:
        connection.close()
        return None

    messages = connection.execute("""
        SELECT * FROM messages
        WHERE conversation_id = ?
        ORDER BY id ASC
    """, (conversation_id,)).fetchall()

    connection.close()

    return {
        "id": conversation["id"],
        "title": conversation["title"],
        "provider": conversation["provider"],
        "model": conversation["model"],
        "created_at": conversation["created_at"],
        "updated_at": conversation["updated_at"],
        "messages": [dict(message) for message in messages]
    }

def add_message(conversation_id, role, content, created_at):

    connection = get_connection()

    connection.execute("""
        INSERT INTO messages (
            conversation_id,
            role,
            content,
            created_at
        )
        VALUES (?, ?, ?, ?)
    """, (
        conversation_id,
        role,
        content,
        created_at
    ))

    connection.execute("""
        UPDATE conversations
        SET updated_at = ?
        WHERE id = ?
    """, (created_at, conversation_id))

    connection.commit()
    connection.close()


def delete_conversation(conversation_id):

    connection = get_connection()

    cursor = connection.execute("""
        DELETE FROM conversations
        WHERE id = ?
    """, (conversation_id,))

    connection.commit()

    deleted = cursor.rowcount > 0

    connection.close()

    return deleted

def add_exchange(
    conversation_id,
    user_content,
    assistant_content,
    created_at,
    title=None
):

    connection = get_connection()

    try:

        if title is not None:
            connection.execute("""
                UPDATE conversations
                SET title = ?
                WHERE id = ?
            """, (title, conversation_id))

        connection.execute("""
            INSERT INTO messages (
                conversation_id,
                role,
                content,
                created_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            conversation_id,
            "user",
            user_content,
            created_at
        ))

        connection.execute("""
            INSERT INTO messages (
                conversation_id,
                role,
                content,
                created_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            conversation_id,
            "assistant",
            assistant_content,
            created_at
        ))

        connection.execute("""
            UPDATE conversations
            SET updated_at = ?
            WHERE id = ?
        """, (created_at, conversation_id))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()