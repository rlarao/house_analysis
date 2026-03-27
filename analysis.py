#%%
import json
import os
import glob
import pandas as pd
from src.models import House, Scenario, Apartment
from src.engine import ScenarioEngine
from src.visualizer import Visualizer
from src.utils import SmartFormatter

def load_json_files(directory: str, model_class):
    items = []
    files = glob.glob(os.path.join(directory, '*.json'))
    for f in files:
        with open(f, 'r') as file:
            data = json.load(file)
            items.append(model_class(**data))
    return items

#%%
base_dir = os.path.dirname(os.path.abspath(__file__))
houses_dir = os.path.join(base_dir, 'data', 'houses')
apartments_dir = os.path.join(base_dir, 'data', 'apartments')

#%%
scenarios = ScenarioEngine.generate_grid(
    annual_rates=[0.055, 0.065],
    appreciation_rates=[0.03],
    hold_years=[5],
    roommate_incomes=[0, 1400],
    relo_options=[False, True],
    loan_terms=[30],
    investment_return = 0.05
)


houses = load_json_files(houses_dir, House)
apartments = load_json_files(apartments_dir, Apartment)
#%%
apartments[0]
#%%

engine = ScenarioEngine(houses, [apartments[1]], scenarios)
results_df = engine.run()

leaderboard = results_df.sort_values(by=['delta_net_worth', 'buy_irr_annual'], ascending=[False, False])
#%%
Visualizer.plot_delta_net_worth(results_df)
Visualizer.plot_sensitivity(results_df, houses, scenarios, apartments, house_idx=0, scenario_idx=0, apt_idx=0)
#%%

cols_to_print = ['house_id', 'apt_id', 'scenario_id', 'delta_net_worth', 'buy_irr_annual', 'breakeven_year', 'buy_net_worth_end', 'rent_net_worth_end']
display_df = leaderboard[cols_to_print].copy()
financial_cols = ['delta_net_worth', 'buy_net_worth_end', 'rent_net_worth_end']
for col in financial_cols:
    display_df[col] = display_df[col].apply(SmartFormatter.format_value)

display_df['buy_irr_annual'] = display_df['buy_irr_annual'].apply(lambda x: f"{x*100:.1f}%" if pd.notna(x) else "N/A")

display_df
#%%

print(display_df.head(50).to_string(index=False))
#%%