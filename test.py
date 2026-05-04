import sqlite3

conn = sqlite3.connect('detector_results.db')
cursor = conn.cursor()

cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()

for table in tables:
    table_name = table[0]
    print(f"Таблица {table_name}")

    cursor.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()

    col_names = [desc[0] for desc in cursor.description]
    print(col_names)

    for row in rows:
        print(row)

conn.close()
