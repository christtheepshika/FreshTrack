import sqlite3
import hashlib
import secrets
import hmac

DB_NAME = "freshtrack.db"
HASH_ITERATIONS = 310_000


def connect_db():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        HASH_ITERATIONS
    ).hex()

    return salt, password_hash


def create_table():
    conn = connect_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL COLLATE NOCASE UNIQUE,
            password_salt TEXT NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS groceries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT NOT NULL,
            purchase_date TEXT NOT NULL,
            expiry_date TEXT NOT NULL,
            status TEXT DEFAULT 'Available',
            user_id INTEGER,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Add user_id safely to an existing FreshTrack database.
    columns = [
        row[1] for row in conn.execute("PRAGMA table_info(groceries)").fetchall()
    ]
    if "user_id" not in columns:
        conn.execute("ALTER TABLE groceries ADD COLUMN user_id INTEGER")

    conn.commit()
    conn.close()


def register_user(username, password):
    username = username.strip()

    if len(username) < 3 or len(username) > 30:
        return False, "Username must be between 3 and 30 characters.", None

    if any(character.isspace() for character in username):
        return False, "Username cannot contain spaces.", None

    if len(password) < 8:
        return False, "Password must contain at least 8 characters.", None

    salt, password_hash = hash_password(password)

    conn = connect_db()
    try:
        cursor = conn.execute(
            """
            INSERT INTO users (username, password_salt, password_hash)
            VALUES (?, ?, ?)
            """,
            (username, salt, password_hash)
        )
        conn.commit()
        return True, "Account created successfully.", cursor.lastrowid
    except sqlite3.IntegrityError:
        return False, "That username is already taken. Choose another.", None
    finally:
        conn.close()


def authenticate_user(username, password):
    conn = connect_db()
    user = conn.execute(
        """
        SELECT id, password_salt, password_hash
        FROM users
        WHERE username = ? COLLATE NOCASE
        """,
        (username.strip(),)
    ).fetchone()
    conn.close()

    if user is None:
        return None

    salt, saved_hash = user[1], user[2]
    _, entered_hash = hash_password(password, salt)

    if hmac.compare_digest(entered_hash, saved_hash):
        return user[0]

    return None


def get_username(user_id):
    conn = connect_db()
    row = conn.execute(
        "SELECT username FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()
    conn.close()
    return row[0] if row else ""


def claim_unassigned_items(user_id):
    """Assign old shared items to the first account that signs in after upgrade."""
    conn = connect_db()
    conn.execute(
        "UPDATE groceries SET user_id = ? WHERE user_id IS NULL",
        (user_id,)
    )
    conn.commit()
    conn.close()


def add_item(user_id, name, quantity, unit, purchase_date, expiry_date):
    conn = connect_db()
    conn.execute("""
        INSERT INTO groceries
        (name, quantity, unit, purchase_date, expiry_date, user_id)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (name, quantity, unit, purchase_date, expiry_date, user_id))
    conn.commit()
    conn.close()


def view_items(user_id):
    conn = connect_db()
    items = conn.execute("""
        SELECT id, name, quantity, unit, purchase_date, expiry_date, status
        FROM groceries
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,)).fetchall()
    conn.close()
    return items


def update_item(user_id, item_id, name, quantity, unit,
                purchase_date, expiry_date):
    conn = connect_db()
    conn.execute("""
        UPDATE groceries
        SET name = ?,
            quantity = ?,
            unit = ?,
            purchase_date = ?,
            expiry_date = ?
        WHERE id = ? AND user_id = ?
    """, (
        name, quantity, unit, purchase_date, expiry_date, item_id, user_id
    ))
    conn.commit()
    conn.close()


def delete_item(user_id, item_id):
    conn = connect_db()
    conn.execute(
        "DELETE FROM groceries WHERE id = ? AND user_id = ?",
        (item_id, user_id)
    )
    conn.commit()
    conn.close()


def update_status(user_id, item_id, status):
    conn = connect_db()
    conn.execute("""
        UPDATE groceries
        SET status = ?
        WHERE id = ? AND user_id = ?
    """, (status, item_id, user_id))
    conn.commit()
    conn.close()
