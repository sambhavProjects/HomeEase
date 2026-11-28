import sqlite3

connection = sqlite3.connect("bookings.db")
cursor = connection.cursor()

result = cursor.execute(
    "SELECT name FROM sqlite_master WHERE type='table'"
)

print(result.fetchall())

connection.close()