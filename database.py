import sqlite3

DB_NAME = "cookbook.db"

def initialize_db():
    """Creates the database tables if they don't exist."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # --- NEW: Table for Providers, possible room for expansion later w/ automated/comprehensive list ---
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS providers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );
    """)
    
    # --- UPDATED: Components Table ---
    # Added provider_id and catalog_number
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS components (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        stock_concentration REAL NOT NULL,
        units TEXT NOT NULL,
        lot_number TEXT,
        provider_id INTEGER, 
        catalog_number TEXT,
        FOREIGN KEY(provider_id) REFERENCES providers(id)
    );
    """)
    
    # (This table is unchanged, please dont mess with it...)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS protocols (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );
    """)
    
    # (This table is unchanged, also pls dont mess..)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS protocol_components (
        protocol_id INTEGER,
        component_id INTEGER,
        final_concentration REAL NOT NULL,
        final_units TEXT NOT NULL,
        FOREIGN KEY(protocol_id) REFERENCES protocols(id),
        FOREIGN KEY(component_id) REFERENCES components(id),
        PRIMARY KEY (protocol_id, component_id)
    );
    """)
    
    conn.commit()
    conn.close()
    print("Database initialized successfully.")

if __name__ == "__main__":
    initialize_db()