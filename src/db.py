import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = Path(__file__).parent.parent
DB_PATH = BASE_DIR / "users.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database, handles schema migration, and seeds default admin."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user'
        )
    ''')
    
    # Check if we need to migrate the 'role' column (if DB existed prior)
    cursor.execute("PRAGMA table_info(users)")
    columns = [col['name'] for col in cursor.fetchall()]
    if 'role' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'user'")
        cursor.execute("UPDATE users SET role = 'admin' WHERE username = 'admin'")
        print("Migrated users table to include 'role' column.")
    
    # Check if we have any users
    cursor.execute('SELECT COUNT(*) FROM users')
    count = cursor.fetchone()[0]
    
    if count == 0:
        # Seed default admin user
        default_hash = generate_password_hash("admin")
        cursor.execute(
            'INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)',
            ("admin", default_hash, "admin")
        )
        print("Seeded default 'admin' user into users.db")
        
    conn.commit()
    conn.close()

def verify_user(username: str, password: str):
    """Verifies a user's password and returns their profile if valid."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT username, password_hash, role FROM users WHERE username = ?', (username,))
    row = cursor.fetchone()
    conn.close()
    
    if row and check_password_hash(row['password_hash'], password):
        return {"username": row["username"], "role": row["role"]}
    return None

def get_all_users():
    """Returns a list of all users."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT username, role FROM users ORDER BY role, username')
    rows = cursor.fetchall()
    conn.close()
    return [{"username": r["username"], "role": r["role"]} for r in rows]

def add_user(username: str, password: str, role: str = "user"):
    """Adds a new user to the database."""
    conn = get_db()
    cursor = conn.cursor()
    try:
        pw_hash = generate_password_hash(password)
        cursor.execute(
            'INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)',
            (username, pw_hash, role)
        )
        conn.commit()
        return True, "User created successfully."
    except sqlite3.IntegrityError:
        return False, "Username already exists."
    finally:
        conn.close()

def delete_user(username: str):
    """Deletes a user from the database."""
    if username == "admin":
        return False, "Cannot delete the master admin account."
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM users WHERE username = ?', (username,))
    conn.commit()
    changes = conn.total_changes
    conn.close()
    
    if changes > 0:
        return True, "User deleted successfully."
    return False, "User not found."
