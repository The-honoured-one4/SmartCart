import sqlite3
from modules.database import get_connection

print("SMARTCART ADMIN ACCOUNT SETUP")
print("------------------------------")

username = input("Enter your registered username: ").strip()

connection = get_connection()

user = connection.execute(
    "SELECT id, name FROM users WHERE username = ?",
    (username,)
).fetchone()

if user:
    connection.execute(
        "UPDATE users SET role = 'admin' WHERE username = ?",
        (username,)
    )
    connection.commit()

    print("\nAdmin access successfully granted!")
    print("Name:", user["name"])
    print("Username:", username)
else:
    print("\nUser not found.")
    print("Please register this account first.")

connection.close()