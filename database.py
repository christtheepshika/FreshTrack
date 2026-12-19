import sqlite3

DB_NAME = "freshtrack.db"


def connect_db():
    return sqlite3.connect(DB_NAME)


def create_table():
    conn = connect_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS groceries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT NOT NULL,
            purchase_date TEXT NOT NULL,
            expiry_date TEXT NOT NULL,
            status TEXT DEFAULT 'Available'
        )
    """)

    conn.commit()
    conn.close()


def add_item(name, quantity, unit, purchase_date, expiry_date):
    conn = connect_db()

    conn.execute("""
        INSERT INTO groceries
        (name, quantity, unit, purchase_date, expiry_date)
        VALUES (?, ?, ?, ?, ?)
    """, (name, quantity, unit, purchase_date, expiry_date))

    conn.commit()
    conn.close()


def view_items():
    conn = connect_db()
    items = conn.execute("SELECT * FROM groceries").fetchall()
    conn.close()
    return items
# UPDATE GROCERY
def update_item(item_id, name, quantity, unit,
                purchase_date, expiry_date):

    conn = connect_db()

    conn.execute("""
        UPDATE groceries
        SET name = ?,
            quantity = ?,
            unit = ?,
            purchase_date = ?,
            expiry_date = ?
        WHERE id = ?
    """, (
        name, quantity, unit,
        purchase_date, expiry_date, item_id
    ))

    conn.commit()
    conn.close()


# DELETE GROCERY
def delete_item(item_id):

    conn = connect_db()

    conn.execute(
        "DELETE FROM groceries WHERE id = ?",
        (item_id,)
    )

    conn.commit()
    conn.close()
def update_status(item_id, status):

    conn = connect_db()

    conn.execute("""
        UPDATE groceries
        SET status = ?
        WHERE id = ?
    """, (status, item_id))

    conn.commit()
    conn.close()