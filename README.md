# 🍳 ScientistsCookBook

A Streamlit web app for molecular biologists to manage lab reagents, build protocols, and calculate high-throughput master mixes.



## The Problem

Calculating master mixes for 96-well plates is super annoying, its a tedious process, error-prone, and hard to track. A scientist has to find stock concentrations, check lot numbers, and perform repetitive $M_1V_1=M_2V_2$ calculations, often with complex unit conversions. This manual process is a major source of experimental error and poor data traceability. Inventory management is also a hugenly important and largely ignored part of science and often requires significant bandwidth investment usually by junior members of the scientific team to keep accurate records.

## The Solution

`ScientistsCookBook` solves this by providing a database-backed "cookbook" for the lab.

* **Pantry:** A page to log all common lab stocks (e.g., "10M Tris-HCl"), including their concentrations, units, lot numbers, and providers. Should help with Inventory management.
* **Recipe Book:** A page to build reusable protocols ("recipes") by combining ingredients from the pantry and setting their desired final concentrations.
* **Calculator:** A simple UI to select a protocol, enter the number of samples (e.g., 96) and an overage, and instantly calculate the final master mix.
* **Export Tools:** The app provides "Copy for ELN" and "Download .xlsx" buttons, making data entry into Benchling or other lab notebooks instantaneous and error-free.

## How to Run

1.  Clone this repository.
2.  Create and activate a Python virtual environment.
3.  Install requirements: `pip install -r requirements.txt`
4.  Initialize the database: `python database.py`
5.  Run the app: `streamlit run app.py`