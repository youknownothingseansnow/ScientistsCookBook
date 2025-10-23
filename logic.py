import pandas as pd
import sqlite3

DB_NAME = "cookbook.db"

# --- 1. UNIT CONVERSION ---

# Define our base units
CONCENTRATION_UNITS = {
    'M': 1.0,
    'mM': 1e-3,
    'µM': 1e-6,
    'nM': 1e-9
}

# Mass/Volume units
MASS_VOL_UNITS = {
    'g/mL': 1.0,
    'mg/mL': 1e-3,
    'µg/mL': 1e-6,
    'ng/mL': 1e-9,
    'g/L': 1e-3,
    'mg/L': 1e-6,
    'µg/L': 1e-9,
    'ng/L': 1e-12,
    # This one is super special, but common in biology labs
    'ng/µL': 1e-6  # ng/µL is the same as mg/mL or µg/nL
}

def get_base_concentration(value, unit):
    """
    Converts a given concentration to its Molar (M) equivalent.
    Returns (base_value, base_unit_type)
    """
    if unit in CONCENTRATION_UNITS:
        return value * CONCENTRATION_UNITS[unit], "Molar"
    elif unit in MASS_VOL_UNITS:
        return value * MASS_VOL_UNITS[unit], "Mass/Vol (g/mL)"
    elif unit == '%':
        # Assuming % is (w/v), e.g., 10% = 10 g / 100 mL = 0.1 g/mL
        return value / 100.0, "Mass/Vol (g/mL)"
    elif unit == 'X':
        # 'X' is a relative unit, e.g., 50X stock to 1X final
        return value, "X"
    else:
        raise ValueError(f"Unknown unit: {unit}")

# --- 2. CORE CALCULATION LOGIC ---

def db_connect():
    """Returns a database connection."""
    return sqlite3.connect(DB_NAME)

def get_recipe_for_calc(protocol_id):
    """Fetches the raw recipe data needed for calculation."""
    with db_connect() as conn:
        query = """
        SELECT
            c.name AS component_name,
            c.stock_concentration,
            c.units AS stock_units,
            pc.final_concentration,
            pc.final_units,
            c.lot_number,
            c.provider_id,
            p.name as provider_name
        FROM protocol_components AS pc
        JOIN components AS c ON pc.component_id = c.id
        LEFT JOIN providers p ON c.provider_id = p.id
        WHERE pc.protocol_id = ?
        """
        df = pd.read_sql_query(query, conn, params=(int(protocol_id),))
    return df

def calculate_master_mix(protocol_id, num_samples, overage_percent):
    """
    Calculates the master mix recipe for a given protocol.
    Returns a DataFrame with the final recipe.
    """
    recipe_df = get_recipe_for_calc(protocol_id)
    
    if recipe_df.empty:
        return pd.DataFrame() # Return an empty DF if protocol is empty

    # Calculate the total "N" (samples + overage)
    n_total = num_samples * (1 + (overage_percent / 100.0))
    
    final_recipe = []
    
    # We need a "total final volume" to handle percentages.
    # For now, we'll assume a standard 50 µL final reaction volume
    # This is a simplification for V1.
    # TODO: Add a "Final Reaction Volume" field to the protocol
    FINAL_REACTION_VOLUME_uL = 50.0 

    for _, row in recipe_df.iterrows():
        stock_val, stock_type = get_base_concentration(row['stock_concentration'], row['stock_units'])
        final_val, final_type = get_base_concentration(row['final_concentration'], row['final_units'])

        # Check that unit types are compatible (e.g., Molar with Molar)
        if stock_type != final_type:
            raise TypeError(f"Incompatible units for {row['component_name']}: {stock_type} and {final_type}")

        # --- The M1V1 = M2V2 calculation ---
        # V1 = (M2 * V2) / M1
        # V1 = Volume of stock to add per sample
        # M2 = Final Concentration
        # V2 = Final Reaction Volume (e.g., 50 µL)
        # M1 = Stock Concentration
        
        # We'll use µL as our base volume unit for the recipe
        v2_uL = FINAL_REACTION_VOLUME_uL
        
        if stock_val == 0:
            volume_per_sample_uL = 0.0
        else:
            volume_per_sample_uL = (final_val * v2_uL) / stock_val
        
        total_volume_to_add_uL = volume_per_sample_uL * n_total
        
        final_recipe.append({
            "Component": row['component_name'],
            "Provider": row['provider_name'],
            "Lot #": row['lot_number'],
            "Stock": f"{row['stock_concentration']} {row['stock_units']}",
            "Final": f"{row['final_concentration']} {row['final_units']}",
            "Volume per Sample (µL)": round(volume_per_sample_uL, 2),
            "Total Volume for Mix (µL)": round(total_volume_to_add_uL, 2)
        })

    return pd.DataFrame(final_recipe)