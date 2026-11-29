from db import get_connection

try:
    connection = get_connection()
    print("Connected to auto_gear_db!")

    cursor = connection.cursor()
    cursor.execute("SHOW TABLES")

    print("Database tables:")
    for row in cursor.fetchall():
        print("-", row[0])

    cursor.close()
    connection.close()

except Exception as error:
    print("Connection failed:")
    print(error)
