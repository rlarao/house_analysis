from dataclasses import dataclass, asdict
import math
from typing import List, Optional

@dataclass
class House:
    house_id: str
    purchase_price: float
    tax_rate: float
    hoa_annual: float
    insurance_annual: float
    maintenance_pct: float = 0.01
    closing_cost_pct: float = 0.03
    selling_cost_pct: float = 0.07
    initial_repairs: float = 0.0
    incentives_credit: float = 0.0
    tax_growth_mode: str = 'value_linked'
    appreciation_rate: Optional[float] = None

@dataclass
class Apartment:
    apt_id: str
    rent_monthly: float
    rent_inflation: float = 0.03

@dataclass
class Scenario:
    scenario_id: str
    annual_rate: float
    loan_term_years: int
    hold_years: int
    appreciation_rate: float
    investment_return: float
    down_payment_pct: float = 0.20
    roommate_income_monthly: float = 0.0
    relo_closing_reimbursed: bool = False
    relo_caps: float = math.inf
    discount_rate: Optional[float] = None

    def __post_init__(self):
        if self.discount_rate is None:
            self.discount_rate = self.investment_return

@dataclass
class BuySimulationResult:
    adjusted_purchase_price: float
    upfront_outflow: float
    mortgage_payment: float
    owner_monthly_all_in_first_month: float
    owner_monthly_all_in_avg: float
    remaining_balance_end: float
    home_value_end: float
    net_sale_proceeds: float
    buy_net_worth_end: float
    cum_cash_outflows: float
    buy_irr_annual: Optional[float]
    buy_npv: float
    _monthly_outflows: List[float]
    _upfront_outflow: float
    
    def to_dict(self):
        return asdict(self)

@dataclass
class RentSimulationResult:
    rent_monthly_first_year_avg: float
    rent_monthly_avg: float
    rent_net_worth_end: float
    _monthly_rents: List[float]
    
    def to_dict(self):
        return asdict(self)
