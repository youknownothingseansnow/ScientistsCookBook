import io # For in-memory Excel file
from streamlit_extras.keyboard_text import key # For copy-to-clipboard functionality
import streamlit as st
import pandas as pd
import sqlite3
from logic import calculate_master_mix # <-- Import the "brains"
import io # <-- Need this for the Excel export

DB_NAME = "cookbook.db"

def db_connect():
    """Returns a database connection."""
    return sqlite3.connect(DB_NAME)

def get_all_protocols():
    """Fetches all protocol names and their IDs."""
    with db_connect() as conn:
        df = pd.read_sql_query("SELECT id, name FROM protocols ORDER BY name", conn)
    return df

# --- 1. PAGE CONFIGURATION ---
st.set_page_config(
    page_title="ScientistsCookBook",
    layout="wide"
)

# --- 2. MAIN PAGE UI ---
st.title("🍳 ScientistsCookBook: Master Mix Calculator")
st.write("Select a protocol from your cookbook, enter your sample number, and calculate your master mix.")

# Get all protocols for the dropdown
protocols_df = get_all_protocols()

if protocols_df.empty:
    st.warning("Your cookbook is empty. Please go to the 'Recipes' page to create a protocol first.")
else:
    # Convert to a list of tuples (id, name)
    protocol_options = list(protocols_df.itertuples(index=False, name=None))
    
    with st.form(key="calculator_form"):
        # --- 3. USER INPUTS ---
        selected_protocol = st.selectbox(
            "Select Protocol:",
            options=protocol_options,
            format_func=lambda opt: opt[1] # Show only the name
        )
        
        num_samples = st.number_input(
            "Number of Samples (N)", 
            min_value=1, 
            value=1, 
            step=1
        )
        
        overage_percent = st.number_input(
            "Overage (%)",
            min_value=0,
            value=10, # Default to 10%
            step=1
        )
        
        calculate_button = st.form_submit_button("Calculate Master Mix")
        
        # --- 4. CALCULATION LOGIC ---
        if calculate_button:
            if selected_protocol:
                protocol_id = selected_protocol[0] # Get the ID
                
                with st.spinner("Calculating your mix... 🧪"):
                    try:
                        recipe_df = calculate_master_mix(
                            protocol_id, 
                            num_samples, 
                            overage_percent
                        )
                        
                        # Save the result to session state
                        st.session_state['recipe_df'] = recipe_df
                        
                    except Exception as e:
                        st.error(f"An error occurred during calculation: {e}")
                        st.error("Please check your unit conversions in the 'Recipes' page.")

# --- 5. DISPLAY RESULTS ---
if 'recipe_df' in st.session_state:
    st.divider()
    st.header("✅ Your Master Mix Recipe")

    recipe_df = st.session_state['recipe_df'] # Get the DataFrame from memory

    if recipe_df.empty:
        st.warning("This protocol has no ingredients. Please edit it on the 'Recipes' page.")
    else:
        st.dataframe(
            recipe_df, 
            hide_index=True,
            use_container_width=True
        )

        st.subheader("Export Recipe")
        col1, col2 = st.columns(2)

        # --- FEATURE 1: Download .xlsx ---
        with col1:
            # Create an in-memory Excel file
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                recipe_df.to_excel(writer, sheet_name='MasterMix_Recipe', index=False)

            st.download_button(
                label="📥 Download .xlsx",
                data=output.getvalue(),
                file_name="MasterMix_Recipe.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        # --- FEATURE 2: Copy for ELN ---
        with col2:
            # Convert the DataFrame to a Markdown string (perfect for ELNs)
            recipe_markdown = recipe_df.to_markdown(index=False)

            if st.button("📋 Copy for Benchling/ELN"):
                # This is a small hack from streamlit-extras to copy text
                key(recipe_markdown, " ") 
                st.toast("Recipe copied to clipboard!")