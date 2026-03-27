import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from dataclasses import asdict

class Visualizer:
    @staticmethod
    def plot_delta_net_worth(results_df: pd.DataFrame, filename: str = 'plot_a_delta_nw.png'):
        # Use pivot_table to handle cases where there are multiple apartments/scenarios per house
        pivot_df = results_df.pivot_table(index='scenario_id', columns='house_id', values='delta_net_worth', aggfunc='mean')
        fig, ax = plt.subplots(figsize=(10, 6))
        pivot_df.plot(kind='bar', ax=ax)
        ax.set_title('Delta Net Worth (Buy - Rent) by House and Scenario')
        ax.set_ylabel('Delta Net Worth ($)')
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(filename)
        plt.close()

    @staticmethod
    def plot_timeseries(results_df: pd.DataFrame, house_id: str, scenario_id: str, apt_id: str = None, filename: str = 'plot_b_timeseries.png'):
        cond = (results_df['house_id'] == house_id) & (results_df['scenario_id'] == scenario_id)
        if apt_id:
            cond &= (results_df['apt_id'] == apt_id)
            
        matches = results_df[cond]
        if matches.empty:
            print(f"No data found for {house_id} and {scenario_id} and {apt_id}")
            return
            
        selected_row = matches.iloc[0]
        owner_ts = selected_row['_monthly_outflows']
        rent_ts = selected_row['_monthly_rents']
        
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.plot(owner_ts, label='Owner All-in (after roommate income)')
        ax.plot(rent_ts, label='Rent')
        ax.set_title(f'Monthly Cashflows: {house_id} / {scenario_id}')
        ax.set_xlabel('Months')
        ax.set_ylabel('Monthly Payments ($)')
        ax.legend()
        plt.tight_layout()
        plt.savefig(filename)
        plt.close()

    @staticmethod
    def plot_sensitivity(results_df: pd.DataFrame, houses: list, scenarios: list, apartments: list,
                        house_idx: int = 0, scenario_idx: int = 0, apt_idx: int = 0, filename: str = 'plot_c_sensitivity.png'):
        
        # Avoid circular imports
        from .models import Scenario
        from .simulators import BuySimulator, RentSimulator
        
        house = houses[house_idx]
        base_scenario = scenarios[scenario_idx]
        apt = apartments[apt_idx]
        
        rates = np.linspace(0.04, 0.09, 6)
        apps = [0.0, 0.03, 0.06]
        
        fig, ax = plt.subplots(figsize=(10, 6))
        for app in apps:
            deltas = []
            for r in rates:
                test_s_dict = asdict(base_scenario)
                test_s_dict['annual_rate'] = float(r)
                test_s_dict['appreciation_rate'] = float(app)
                test_scenario = Scenario(**test_s_dict)
                
                tb = BuySimulator(house, test_scenario, apt).simulate()
                tr = RentSimulator(test_scenario, apt, tb._monthly_outflows, tb._upfront_outflow).simulate()
                
                deltas.append(tb.buy_net_worth_end - tr.rent_net_worth_end)
                
            ax.plot(rates * 100, deltas, marker='o', label=f'Appr = {app*100}%')
            
        ax.set_title(f"Sensitivity: Delta NW vs Interest Rate ({house.house_id}, {base_scenario.hold_years}Yr Hold)")
        ax.set_xlabel('Interest Rate (%)')
        ax.set_ylabel('Delta Net Worth ($)')
        ax.legend()
        ax.grid(True, linestyle='--', alpha=0.7)
        plt.tight_layout()
        plt.savefig(filename)
        plt.close()
