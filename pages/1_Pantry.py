import streamlit as st
import sqlite3
import pandas as pd

DB_NAME = "cookbook.db"

# --- DATABASE FUNCTIONS ---

def db_connect():
    """Returns a database connection."""
    return sqlite3.connect(DB_NAME)

# --- Provider Functions ---
def add_provider(name):
    try:
        with db_connect() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO providers (name) VALUES (?)", (name,))
            conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False # Name was not unique

def get_all_providers():
    with db_connect() as conn:
        # Fetch ID and Name, which we'll need for the selectbox
        df = pd.read_sql_query("SELECT id, name FROM providers ORDER BY name", conn)
    return df

# --- Component Functions (Updated) ---
def add_component(name, stock_conc, units, lot, provider_id, catalog_num):
    with db_connect() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO components 
            (name, stock_concentration, units, lot_number, provider_id, catalog_number) 
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name, stock_conc, units, lot, provider_id, catalog_num)
        )
        conn.commit()

def get_all_components_display():
    # This is a "display" function that uses a JOIN to get the provider name
    with db_connect() as conn:
        query = """
        SELECT 
            c.id, 
            c.name, 
            p.name AS provider, 
            c.catalog_number,
            c.stock_concentration, 
            c.units, 
            c.lot_number
        FROM components c
        LEFT JOIN providers p ON c.provider_id = p.id
        """
        df = pd.read_sql_query(query, conn)
    return df

def get_component_details(component_id):
    with db_connect() as conn:
        cursor = conn.cursor()
        # Fetch all new fields, including the provider_id
        cursor.execute("SELECT id, name, stock_concentration, units, lot_number, provider_id, catalog_number FROM components WHERE id = ?", (component_id,))
        return cursor.fetchone() 

def update_component(id, name, stock_conc, units, lot, provider_id, catalog_num):
    with db_connect() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE components
            SET name = ?, stock_concentration = ?, units = ?, lot_number = ?,
                provider_id = ?, catalog_number = ?
            WHERE id = ?
            """,
            (name, stock_conc, units, lot, provider_id, catalog_num, id)
        )
        conn.commit()

def delete_component(id):
    with db_connect() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM protocol_components WHERE component_id = ?", (id,))
        cursor.execute("DELETE FROM components WHERE id = ?", (id,))
        conn.commit()

# --- STREAMLIT PAGE ---

st.set_page_config(page_title="Pantry", layout="wide")
st.title("🫙 Pantry: Manage Lab Stocks")

# --- 1. MANAGE PROVIDERS (new addition, lets see if this is useful..) ---
st.header("1. Manage Providers")
col1, col2 = st.columns([1, 2])

with col1:
    with st.form(key="add_provider_form", clear_on_submit=True):
        new_provider_name = st.text_input("New Provider Name", "e.g., NEB, ThermoFisher")
        submit_provider = st.form_submit_button("Add Provider")
        
        if submit_provider:
            if add_provider(new_provider_name):
                st.success(f"Added {new_provider_name}")
                st.rerun()
            else:
                st.error("This provider already exists.")
with col2:
    st.subheader("Current Providers")
    st.dataframe(get_all_providers(), hide_index=True)

st.divider()

# --- 2. ADD NEW COMPONENT FORM (seems to work?) ---
st.header("2. Add New Component")

# Get provider data for the dropdown
providers_df = get_all_providers()
# Create a list of tuples: (id, name)
provider_options = list(providers_df.itertuples(index=False, name=None))
# Add a "None" option for components with no provider
provider_options_with_none = [(None, "N/A")] + provider_options

with st.form(key="add_component_form", clear_on_submit=True):
    name = st.text_input("Component Name", "e.g., Q5 Polymerase")
    
    # Dropdown for providers
    selected_provider = st.selectbox(
        "Provider:",
        options=provider_options_with_none,
        format_func=lambda opt: opt[1] # Show only the name
    )
    
    catalog_num = st.text_input("Catalog # (Optional)")
    stock_conc = st.number_input("Stock Concentration", min_value=0.0, format="%.2f")
    units = st.selectbox("Units", ["M", "mM", "µM", "nM", "ng/µL", "%", "X"])
    lot = st.text_input("Lot # (Optional)")
    
    submit_button = st.form_submit_button("Add Component to Pantry")
    if submit_button:
        # Get the ID from the selected tuple
        provider_id = selected_provider[0] 
        add_component(name, stock_conc, units, lot, provider_id, catalog_num)
        st.success(f"Added {name} to pantry!")
        st.rerun()

st.divider()

# --- 3. EDIT/DELETE COMPONENT SECTION (tweaked...) ---
st.header("3. Edit or Delete Component")

all_components_df = get_all_components_display() # Use the display function

if all_components_df.empty:
    st.info("No components in pantry to edit.")
else:
    component_list = [
        (row['id'], f"{row['name']} (Cat#: {row['catalog_number'] or 'N/A'})") 
        for index, row in all_components_df.iterrows()
    ]
    
    options = [None] + component_list
    selected_option = st.selectbox(
        "Select Component to Edit:",
        options=options,
        format_func=lambda option: "Select a component..." if option is None else option[1]
    )

    if selected_option is not None:
        selected_id = selected_option[0]
        comp_details = get_component_details(selected_id)
        
        if comp_details:
            # Unpack: (id, name, stock_conc, units, lot, provider_id, catalog_num)
            
            # Find the index of the unit
            try:
                unit_index = ["M", "mM", "µM", "nM", "ng/µL", "%", "X"].index(comp_details[3])
            except ValueError:
                unit_index = 0
            
            # Find the index of the provider
            current_provider_id = comp_details[5]
            provider_indices = [i for i, opt in enumerate(provider_options_with_none) if opt[0] == current_provider_id]
            provider_index = provider_indices[0] if provider_indices else 0 # Default to N/A

            with st.form(key="edit_component_form"):
                st.subheader(f"Editing: {comp_details[1]}")
                
                edit_name = st.text_input("Component Name", value=comp_details[1])
                
                edit_provider = st.selectbox(
                    "Provider:",
                    options=provider_options_with_none,
                    format_func=lambda opt: opt[1],
                    index=provider_index # Pre-select the current provider
                )
                
                edit_catalog_num = st.text_input("Catalog #", value=comp_details[6])
                edit_stock_conc = st.number_input("Stock Concentration", value=comp_details[2], format="%.2f")
                edit_units = st.selectbox("Units", ["M", "mM", "µM", "nM", "ng/µL", "%", "X"], index=unit_index)
                edit_lot = st.text_input("Lot # (Optional)", value=comp_details[4])
                
                col1, col2 = st.columns([1, 1])
                with col1:
                    update_button = st.form_submit_button("Update Component")
                with col2:
                    delete_button = st.form_submit_button("DELETE Component")

                if update_button:
                    edit_provider_id = edit_provider[0]
                    update_component(selected_id, edit_name, edit_stock_conc, edit_units, edit_lot, edit_provider_id, edit_catalog_num)
                    st.success(f"Updated {edit_name}!")
                    st.rerun()

                if delete_button:
                    delete_component(selected_id)
                    st.warning(f"Deleted {comp_details[1]}!")
                    st.rerun()

st.divider()

# --- 4. CURRENT PANTRY TABLE (UPDATED) ---
st.header("4. Current Pantry Components")
st.dataframe(get_all_components_display(), use_container_width=True, hide_index=True)