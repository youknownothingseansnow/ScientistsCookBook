import streamlit as st
import sqlite3
import pandas as pd

DB_NAME = "cookbook.db"

# --- DATABASE FUNCTIONS ---

def db_connect():
    """Returns a database connection."""
    return sqlite3.connect(DB_NAME)

def get_all_protocols():
    """Fetches all protocol names and their IDs."""
    with db_connect() as conn:
        df = pd.read_sql_query("SELECT id, name FROM protocols", conn)
    return df

def get_all_components():
    """Fetches all component names and their IDs."""
    with db_connect() as conn:
        df = pd.read_sql_query("SELECT id, name FROM components", conn)
    return df

def add_new_protocol(name):
    """Adds a new protocol name to the 'protocols' table."""
    try:
        with db_connect() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO protocols (name) VALUES (?)", (name,))
            conn.commit()
        return True
    except sqlite3.IntegrityError:
        # This happens if the name is not unique
        return False

def add_component_to_protocol(protocol_id, component_id, final_conc, final_units):
    """Links a component to a protocol in the 'protocol_components' table."""
    with db_connect() as conn:
        cursor = conn.cursor()
        # Use INSERT OR REPLACE to allow easy updating
        cursor.execute(
            """
            INSERT OR REPLACE INTO protocol_components 
            (protocol_id, component_id, final_concentration, final_units) 
            VALUES (?, ?, ?, ?)
            """,
            (protocol_id, component_id, final_conc, final_units)
        )
        conn.commit()

def get_protocol_recipe(protocol_id):
    """
    Fetches the full recipe for a given protocol_id, 
    joining tables to get component names.
    """
    with db_connect() as conn:
        query = """
        SELECT
            c.name AS Component,
            pc.final_concentration AS "Final Concentration",
            pc.final_units AS Units,
            c.stock_concentration AS "Stock Concentration",
            c.units AS "Stock Units",
            c.lot_number AS "Lot #"
        FROM protocol_components AS pc
        JOIN components AS c ON pc.component_id = c.id
        WHERE pc.protocol_id = ?
        """
        df = pd.read_sql_query(query, conn, params=(protocol_id,))
    return df

# --- STREAMLIT PAGE ---

st.set_page_config(page_title="Recipes", layout="wide")
st.title("📖 Recipe Book: Build & View Protocols")

# --- 1. CREATE A NEW PROTOCOL ---
st.header("1. Create a New Protocol")
with st.form(key="add_protocol_form", clear_on_submit=True):
    new_protocol_name = st.text_input("New Protocol Name", "e.g., qPCR Mix v1")
    submit_protocol = st.form_submit_button("Create Protocol")
    
    if submit_protocol:
        if add_new_protocol(new_protocol_name):
            st.success(f"Created new protocol: {new_protocol_name}")
            st.rerun()
        else:
            st.error("A protocol with this name already exists.")

st.divider()

# --- 2. ADD COMPONENTS TO A PROTOCOL ---
st.header("2. Add Ingredients to a Protocol")

# Get data for the select boxes
protocols_df = get_all_protocols()
components_df = get_all_components()

if protocols_df.empty:
    st.warning("Please create a protocol first.")
elif components_df.empty:
    st.warning("Please add components to your Pantry first.")
else:
    # Convert DataFrames to lists of tuples (id, name) for the selectbox
    protocol_options = list(protocols_df.itertuples(index=False, name=None))
    component_options = list(components_df.itertuples(index=False, name=None))

    with st.form(key="add_component_form"):
        selected_protocol = st.selectbox(
            "Select Protocol:",
            options=protocol_options,
            format_func=lambda opt: opt[1] # Show only the name
        )
        
        selected_component = st.selectbox(
            "Select Component:",
            options=component_options,
            format_func=lambda opt: opt[1] # Show only the name
        )
        
        final_conc = st.number_input("Target Final Concentration", min_value=0.0, format="%.2f")
        final_units = st.selectbox("Final Units", ["M", "mM", "µM", "nM", "ng/µL", "%", "X"])
        
        submit_component = st.form_submit_button("Add Ingredient to Recipe")
        
        if submit_component:
            # Get the ID from the selected tuple
            protocol_id = selected_protocol[0]
            component_id = selected_component[0]
            
            add_component_to_protocol(protocol_id, component_id, final_conc, final_units)
            st.success(f"Added {selected_component[1]} to {selected_protocol[1]} recipe!")
            # We don't rerun here, so the user can add more components easily

st.divider()

# --- 3. VIEW YOUR PROTOCOLS ---
st.header("3. View Your Cookbook")

# Use the same protocol list from before
if not protocols_df.empty:
    protocol_to_view = st.selectbox(
        "Select a protocol to view its recipe:",
        options=protocol_options,
        format_func=lambda opt: opt[1],
        index=None,
        placeholder="Select a protocol..."
    )

    if protocol_to_view:
        recipe_df = get_protocol_recipe(protocol_to_view[0])
        st.dataframe(recipe_df, hide_index=True, use_container_width=True)
else:
    st.info("Your cookbook is empty. Create a protocol to get started.")