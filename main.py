import json
import os
import glob
from src.models import House, Scenario, Apartment
from src.engine import ScenarioEngine
from src.visualizer import Visualizer

def load_json_files(directory: str, model_class):
    items = []
    files = glob.glob(os.path.join(directory, '*.json'))
    for f in files:
        with open(f, 'r') as file:
            data = json.load(file)
            items.append(model_class(**data))
    return items

def main():
    print("==========================================================")
    print("RENT VS BUY SCENARIO ENGINE (TEXAS SINGLE-FAMILY)")
    print("==========================================================\n")
    
    # Load data from the directories
    base_dir = os.path.dirname(os.path.abspath(__file__))
    houses_dir = os.path.join(base_dir, 'data', 'houses')
    apartments_dir = os.path.join(base_dir, 'data', 'apartments')
    scenarios_dir = os.path.join(base_dir, 'data', 'scenarios')
    
    # Verify directories exist, if not create them
    for d in [houses_dir, apartments_dir, scenarios_dir]:
        os.makedirs(d, exist_ok=True)
        
    houses = load_json_files(houses_dir, House)
    apartments = load_json_files(apartments_dir, Apartment)
    
    # Toggle between JSON files and dynamic Grid
    USE_GRID = True 
    
    if USE_GRID:
        print("Generating dynamic scenario grid...")
        scenarios = ScenarioEngine.generate_grid(
            annual_rates=[0.055, 0.060, 0.065, 0.070, 0.075],
            appreciation_rates=[-0.02, 0.0, 0.03, 0.05],
            hold_years=[3, 5, 7],
            roommate_incomes=[0.0, 1100.0],
            relo_options=[False, True],
            loan_terms=[30, 15]
        )
    else:
        scenarios = load_json_files(scenarios_dir, Scenario)
    
    if not houses or not apartments or not scenarios:
        print("Please ensure you have valid inputs (JSON files or Grid configs).")
        print("Exiting...")
        return
        
    print(f"Loaded {len(houses)} Houses, {len(apartments)} Apartments, and {len(scenarios)} Scenarios.")
    print("Running simulations...\n")
    
    engine = ScenarioEngine(houses, apartments, scenarios)
    results_df = engine.run()
    
    leaderboard = results_df.sort_values(by=['delta_net_worth', 'buy_irr_annual'], ascending=[False, False])
    print(f"--- LEADERBOARD (Top 50 of {len(results_df)} Scenarios by Delta Net Worth) ---")
    cols_to_print = ['house_id', 'apt_id', 'scenario_id', 'delta_net_worth', 'buy_irr_annual', 'breakeven_year', 'buy_net_worth_end', 'rent_net_worth_end']
    print(leaderboard[cols_to_print].head(50).to_string(index=False, float_format='{:.2f}'.format))
    
    Visualizer.plot_delta_net_worth(results_df)
    
    # Plot timeseries for first combination
    first_row = results_df.iloc[0]
    Visualizer.plot_timeseries(results_df, first_row['house_id'], first_row['scenario_id'], first_row['apt_id'])
    
    Visualizer.plot_sensitivity(results_df, houses, scenarios, apartments, house_idx=0, scenario_idx=0, apt_idx=0)
    
    print("\nSimulation completed successfully. Output plots saved to current directory.")

if __name__ == '__main__':
    main()
