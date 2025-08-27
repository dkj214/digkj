import sqlite3
import os

DB_FILE = "karaoke.db"

def connect():
    """
    Connects to the SQLite database file.
    If the file doesn't exist, it will be created.
    Returns a connection object.
    """
    conn = sqlite3.connect(DB_FILE)
    # This allows us to access columns by name
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    """
    Creates the necessary tables in the database if they don't already exist.
    This is like creating the different sections in our notebook.
    """
    conn = connect()
    cursor = conn.cursor()

    # --- Music Library Table ---
    # This table will store the path to every single song file.
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS music_library (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filepath TEXT NOT NULL UNIQUE,
        filename TEXT NOT NULL
    );
    """)

    # --- Singers Table ---
    # This table will store the names of all our singers.
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS singers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );
    """)

    # --- Song History Table ---
    # This table links singers to the songs they've sung.
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS song_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        singer_id INTEGER NOT NULL,
        filepath TEXT NOT NULL,
        key_change INTEGER NOT NULL,
        played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (singer_id) REFERENCES singers (id)
    );
    """)

    # --- Filler Music Table ---
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS filler_music (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filepath TEXT NOT NULL UNIQUE
    );
    """)

    conn.commit()
    conn.close()
    print("Database tables created or already exist.")

def scan_and_add_folder(folder_path):
    """
    Scans a folder for supported music files and adds them to the library.
    """
    supported_extensions = ['.mp3', '.zip', '.mp4', '.avi', '.m4a', '.wav', '.ogg', 'cda', '.flac']

    conn = connect()
    cursor = conn.cursor()

    added_count = 0
    for root, _, files in os.walk(folder_path):
        for file in files:
            if any(file.lower().endswith(ext) for ext in supported_extensions):
                filepath = os.path.join(root, file)
                filename = os.path.basename(filepath)
                # 'OR IGNORE' means if the filepath is already there, just skip it.
                cursor.execute("INSERT OR IGNORE INTO music_library (filepath, filename) VALUES (?, ?)", (filepath, filename))
                if cursor.rowcount > 0:
                    added_count += 1

    conn.commit()
    conn.close()
    print(f"Added {added_count} new songs to the library.")
    return added_count

def search_songs(query):
    """
    Searches the music library for songs matching the query.
    """
    conn = connect()
    cursor = conn.cursor()

    # The '%' are wildcards, so it can match anywhere in the filename.
    search_term = f"%{query}%"
    cursor.execute("SELECT filepath, filename FROM music_library WHERE filename LIKE ? LIMIT 200", (search_term,))

    results = cursor.fetchall()
    conn.close()
    return results

def add_or_get_singer(name):
    """
    Adds a new singer to the database or retrieves the existing one.
    Returns the singer's ID.
    """
    conn = connect()
    cursor = conn.cursor()

    # Check if singer exists
    cursor.execute("SELECT id FROM singers WHERE name = ?", (name,))
    result = cursor.fetchone()

    if result:
        singer_id = result['id']
    else:
        # Add new singer
        cursor.execute("INSERT INTO singers (name) VALUES (?)", (name,))
        singer_id = cursor.lastrowid
        conn.commit()

    conn.close()
    return singer_id

def add_song_to_history(singer_id, filepath, key_change):
    """
    Adds a record of a song performance to the history.
    """
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("INSERT INTO song_history (singer_id, filepath, key_change) VALUES (?, ?, ?)",
                   (singer_id, filepath, key_change))

    conn.commit()
    conn.close()

def get_singer_history():
    """
    Retrieves the full singer history, joining tables to get all relevant data.
    """
    conn = connect()
    cursor = conn.cursor()

    query = """
    SELECT
        s.name AS singer_name,
        h.filepath,
        h.key_change,
        h.played_at,
        m.filename
    FROM song_history h
    JOIN singers s ON h.singer_id = s.id
    JOIN music_library m ON h.filepath = m.filepath
    ORDER BY h.played_at DESC
    """

    cursor.execute(query)
    results = cursor.fetchall()
    conn.close()
    return results


def get_filler_music():
    """
    Retrieves all filepaths from the filler music playlist.
    """
    conn = connect()
    cursor = conn.cursor()
    cursor.execute("SELECT filepath FROM filler_music")
    # We want a simple list of strings, not a list of Row objects
    results = [row['filepath'] for row in cursor.fetchall()]
    conn.close()
    return results

def add_filler_music(filepaths):
    """
    Adds a list of filepaths to the filler music playlist.
    """
    conn = connect()
    cursor = conn.cursor()
    # executemany is efficient for inserting multiple rows
    cursor.executemany("INSERT OR IGNORE INTO filler_music (filepath) VALUES (?)", [(fp,) for fp in filepaths])
    conn.commit()
    conn.close()

def clear_filler_music():
    """
    Deletes all entries from the filler music playlist.
    """
    conn = connect()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM filler_music")
    conn.commit()
    conn.close()


if __name__ == '__main__':
    # This part is for testing. If we run this file directly,
    # it will create the database and tables.
    print("Initializing database...")
    create_tables()
    # Example of scanning a folder (we'll do this from the main app later)
    # if os.path.exists('./songs'):
    #     scan_and_add_folder('./songs')
    #     results = search_songs('love')
    #     print(f"Found {len(results)} songs matching 'love'.")
