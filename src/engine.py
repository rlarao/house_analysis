import pandas as pd
from typing import List, Optional
from dataclasses import asdict
from .models import House, Scenario, Apartment
from .simulators import BuySimulator, RentSimulator

class ScenarioEngine:
    def __init__(self, houses: List[House], apartments: List[Apartment], scenarios: List[Scenario]):
        self.houses = houses
        self.apartments = apartments
        self.scenarios = scenarios
        
    def run(self) -> pd.DataFrame:
        results = []
        
        # Cross product of all evaluations
        for house in self.houses:
            for apt in self.apartments:
                for scenario in self.scenarios:
                    buy_sim = BuySimulator(house, scenario, apt)
                    buy_res = buy_sim.simulate()
                    
                    rent_sim = RentSimulator(scenario, apt, buy_res._monthly_outflows, buy_res._upfront_outflow)
                    rent_res = rent_sim.simulate()
                    
                    breakeven_year = self._find_breakeven_year(house, apt, scenario)
                    
                    r_dict = {
                        'house_id': house.house_id,
                        'apt_id': apt.apt_id,
                        'scenario_id': scenario.scenario_id,
                        'delta_net_worth': buy_res.buy_net_worth_end - rent_res.rent_net_worth_end,
                        'breakeven_year': breakeven_year,
                    }
                    
                    r_dict.update({k: v for k, v in buy_res.to_dict().items() if not k.startswith('_')})
                    r_dict.update({k: v for k, v in rent_res.to_dict().items() if not k.startswith('_')})
                    
                    # Hidden attributes for plotting
                    r_dict['_monthly_outflows'] = buy_res._monthly_outflows
                    r_dict['_monthly_rents'] = rent_res._monthly_rents
                    
                    results.append(r_dict)
                    
        return pd.DataFrame(results)

    def _find_breakeven_year(self, house: House, apt: Apartment, base_scenario: Scenario) -> Optional[int]:
        max_y = base_scenario.hold_years
        for y in range(1, max_y + 1):
            temp_s_dict = asdict(base_scenario)
            temp_s_dict['hold_years'] = y
            temp_scenario = Scenario(**temp_s_dict)
            
            tb = BuySimulator(house, temp_scenario, apt).simulate()
            tr = RentSimulator(temp_scenario, apt, tb._monthly_outflows, tb._upfront_outflow).simulate()
            
            if tb.buy_net_worth_end >= tr.rent_net_worth_end:
                return y
        return None

    @staticmethod
    def generate_grid(
        annual_rates: List[float],
        appreciation_rates: List[float],
        hold_years: List[int],
        roommate_incomes: List[float],
        relo_options: List[bool],
        loan_terms: List[int],
        investment_return: float = 0.07
    ) -> List[Scenario]:
        """Generates a grid of Scenario objects based on input dimensions."""
        import itertools
        scenarios = []
        
        combinations = itertools.product(
            annual_rates,
            appreciation_rates,
            hold_years,
            roommate_incomes,
            relo_options,
            loan_terms
        )
        
        for rate, appr, hold, room, relo, term in combinations:
            sid = f"R{rate*100:.1f}_A{appr*100:.1f}_H{hold}_Room{room}_Relo{relo}_T{term}"
            scenarios.append(Scenario(
                scenario_id=sid,
                annual_rate=rate,
                loan_term_years=term,
                hold_years=hold,
                appreciation_rate=appr,
                investment_return=investment_return,
                roommate_income_monthly=room,
                relo_closing_reimbursed=relo
            ))
            
        return scenarios
