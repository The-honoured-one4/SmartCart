import sqlite3
import os


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

DATABASE_DIR = os.path.join(
    BASE_DIR,
    "database"
)

os.makedirs(DATABASE_DIR, exist_ok=True)

DATABASE_PATH = os.path.join(
    DATABASE_DIR,
    "database.db"
)


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# ==========================================
# CHECK EXISTING TABLE COLUMNS
# ==========================================

def get_table_columns(connection, table_name):

    cursor = connection.execute(
        f"PRAGMA table_info({table_name})"
    )

    return [
        row["name"]
        for row in cursor.fetchall()
    ]


# ==========================================
# ADD MISSING COLUMN
# ==========================================

def add_missing_column(
    connection,
    table_name,
    column_name,
    column_definition
):

    columns = get_table_columns(
        connection,
        table_name
    )

    if column_name not in columns:

        connection.execute(
            f"ALTER TABLE {table_name} "
            f"ADD COLUMN {column_name} {column_definition}"
        )

        print(f"Added column: {table_name}.{column_name}")


# ==========================================
# INITIALIZE DATABASE
# ==========================================

def initialize_database():

    connection = get_connection()

    try:

        # ======================================
        # USERS TABLE
        # ======================================

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL,

                email TEXT UNIQUE,

                username TEXT UNIQUE,

                password_hash TEXT NOT NULL,

                membership TEXT DEFAULT 'Member',

                role TEXT DEFAULT 'customer'

            )
        """)

        # Migrate existing users table

        user_columns = {

            "name": "TEXT",

            "email": "TEXT",

            "username": "TEXT",

            "password_hash": "TEXT",

            "membership": "TEXT DEFAULT 'Member'",

            "role": "TEXT DEFAULT 'customer'"

        }

        for column, definition in user_columns.items():

            add_missing_column(
                connection,
                "users",
                column,
                definition
            )


        # ======================================
        # PRODUCTS TABLE
        # ======================================

        connection.execute("""
            CREATE TABLE IF NOT EXISTS products (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL,

                price REAL NOT NULL,

                description TEXT,

                stock INTEGER DEFAULT 0

            )
        """)


        # ======================================
        # ORDERS TABLE
        # ======================================

        connection.execute("""
            CREATE TABLE IF NOT EXISTS orders (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER,

                order_number TEXT UNIQUE,

                customer_name TEXT,

                phone TEXT,

                address TEXT,

                city TEXT,

                pincode TEXT,

                payment_method TEXT,

                subtotal REAL DEFAULT 0,

                membership_discount REAL DEFAULT 0,

                cart_discount REAL DEFAULT 0,

                seasonal_discount REAL DEFAULT 0,

                total REAL DEFAULT 0,

                status TEXT DEFAULT 'Pending',

                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)

            )
        """)


        # Migrate existing orders table

        order_columns = {

            "user_id": "INTEGER",

            "order_number": "TEXT",

            "customer_name": "TEXT",

            "phone": "TEXT",

            "address": "TEXT",

            "city": "TEXT",

            "pincode": "TEXT",

            "payment_method": "TEXT",

            "subtotal": "REAL DEFAULT 0",

            "membership_discount": "REAL DEFAULT 0",

            "cart_discount": "REAL DEFAULT 0",

            "seasonal_discount": "REAL DEFAULT 0",

            "total": "REAL DEFAULT 0",

            "status": "TEXT DEFAULT 'Pending'",

            "created_at": "TEXT DEFAULT CURRENT_TIMESTAMP"

        }

        for column, definition in order_columns.items():

            add_missing_column(
                connection,
                "orders",
                column,
                definition
            )


        # ======================================
        # ORDER ITEMS TABLE
        # ======================================

        connection.execute("""
            CREATE TABLE IF NOT EXISTS order_items (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                order_id INTEGER NOT NULL,

                product_id INTEGER,

                product_name TEXT,

                price REAL DEFAULT 0,

                quantity INTEGER DEFAULT 1,

                FOREIGN KEY (order_id)
                    REFERENCES orders(id)
                    ON DELETE CASCADE

            )
        """)


        # ======================================
        # DATABASE INDEXES
        # ======================================

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_orders_user_id
            ON orders(user_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_orders_status
            ON orders(status)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_order_items_order_id
            ON order_items(order_id)
        """)


        # ======================================
        # COMMIT CHANGES
        # ======================================

        connection.commit()

        print("\nSmartCart database initialized successfully!")

        print("Users table: Ready")
        print("User roles: Ready")
        print("Products table: Ready")
        print("Orders table: Ready")
        print("Order items table: Ready")

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


# ==========================================
# RUN DATABASECREATE INITIALIZATION
# ==========================================

if __name__ == "__main__":

    initialize_database()