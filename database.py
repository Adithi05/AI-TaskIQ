# database.py
import mysql.connector

def get_connection():
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",        # keep empty unless you set one in phpMyAdmin
        database="task_assigner_db",
        port=3306           # or 3307 if you changed the port earlier
    )
    return connection
