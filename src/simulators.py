import numpy as np
from typing import List, Tuple
from .models import House, Apartment, Scenario, BuySimulationResult, RentSimulationResult
from .utils import MortgageCalculator, FinancialMetrics

class BuySimulator:
    def __init__(self, house: House, scenario: Scenario, apartment: Apartment):
        self.house = house
        self.scenario = scenario
        self.apartment = apartment
        self.hold_months = int(scenario.hold_years * 12)

    def simulate(self) -> BuySimulationResult:
        adjusted_price, upfront_outflow, loan_principal = self._compute_upfront_costs()
        monthly_outflows, mortgage_pmt = self._compute_monthly_cashflows(adjusted_price, loan_principal)
        
        appr_rate = self.house.appreciation_rate if self.house.appreciation_rate is not None else self.scenario.appreciation_rate
        home_value_end = adjusted_price * (1 + appr_rate)**self.scenario.hold_years
        selling_costs = home_value_end * self.house.selling_cost_pct
        remaining_balance = MortgageCalculator.balance_after_months(
            loan_principal, self.scenario.annual_rate, self.scenario.loan_term_years, self.hold_months
        )
        
        assert remaining_balance <= loan_principal + 1e-5, f"Remaining balance {remaining_balance} > principal {loan_principal}"
        
        net_sale_proceeds = home_value_end - selling_costs - remaining_balance
        buy_nw_end = net_sale_proceeds
        cum_outflows = upfront_outflow + sum(monthly_outflows)
        
        irr_annual, npv = self._compute_metrics(upfront_outflow, monthly_outflows, net_sale_proceeds)
        
        return BuySimulationResult(
            adjusted_purchase_price=adjusted_price,
            upfront_outflow=upfront_outflow,
            mortgage_payment=mortgage_pmt,
            owner_monthly_all_in_first_month=monthly_outflows[0] if monthly_outflows else 0.0,
            owner_monthly_all_in_avg=float(np.mean(monthly_outflows)) if monthly_outflows else 0.0,
            remaining_balance_end=remaining_balance,
            home_value_end=home_value_end,
            net_sale_proceeds=net_sale_proceeds,
            buy_net_worth_end=buy_nw_end,
            cum_cash_outflows=cum_outflows,
            buy_irr_annual=irr_annual,
            buy_npv=npv,
            _monthly_outflows=monthly_outflows,
            _upfront_outflow=upfront_outflow
        )

    def _compute_upfront_costs(self) -> Tuple[float, float, float]:
        raw_closing = self.house.purchase_price * self.house.closing_cost_pct
        closing_cost_applied = raw_closing
        price_reduction = 0.0
        
        if self.house.incentives_credit > 0:
            if self.house.incentives_credit <= raw_closing:
                closing_cost_applied = raw_closing - self.house.incentives_credit
            else:
                closing_cost_applied = 0.0
                price_reduction = self.house.incentives_credit - raw_closing
                
        adjusted_price = self.house.purchase_price - price_reduction
        down_payment = adjusted_price * self.scenario.down_payment_pct
        loan_principal = adjusted_price - down_payment
        
        upfront_outflow = down_payment + closing_cost_applied + self.house.initial_repairs
        if self.scenario.relo_closing_reimbursed:
            reimbursed = min(closing_cost_applied, self.scenario.relo_caps)
            upfront_outflow -= reimbursed
            
        return adjusted_price, upfront_outflow, loan_principal

    def _compute_monthly_cashflows(self, adjusted_price: float, loan_principal: float) -> Tuple[List[float], float]:
        mortgage_pmt = MortgageCalculator.monthly_payment(
            loan_principal, self.scenario.annual_rate, self.scenario.loan_term_years
        )
        monthly_outflows = []
        
        appr_rate = self.house.appreciation_rate if self.house.appreciation_rate is not None else self.scenario.appreciation_rate
        for m in range(1, self.hold_months + 1):
            year_idx = (m - 1) // 12
            home_value_t = adjusted_price * (1 + appr_rate)**year_idx
            
            if self.house.tax_growth_mode == 'value_linked':
                tax_monthly = (home_value_t * self.house.tax_rate) / 12
            else:
                tax_monthly = (adjusted_price * self.house.tax_rate) / 12
                
            maint_monthly = (home_value_t * self.house.maintenance_pct) / 12
            
            cost_t = (mortgage_pmt + tax_monthly + self.house.hoa_annual/12 + 
                      self.house.insurance_annual/12 + maint_monthly - 
                      self.scenario.roommate_income_monthly)
            monthly_outflows.append(cost_t)
            
        return monthly_outflows, mortgage_pmt

    def _compute_metrics(self, upfront_outflow: float, monthly_outflows: List[float], net_sale_proceeds: float) -> Tuple[float, float]:
        # Assertions for cashflow logic: treat these as positive dollars paid
        assert upfront_outflow >= 0, f"Upfront outflow should be positive cost: {upfront_outflow}"
        for i, m in enumerate(monthly_outflows):
            assert m >= -1e-6, f"Monthly outflow at month {i+1} should be positive cost: {m}"
            
        cfs = [-upfront_outflow] + [-cf for cf in monthly_outflows]
        if cfs:
            cfs[-1] += net_sale_proceeds
            
        monthly_irr = FinancialMetrics.calculate_irr(cfs)
        if monthly_irr is not None:
            buy_irr_annual = ((1 + monthly_irr)**12 - 1)
        else:
            buy_irr_annual = None
            
        disc_rate_monthly = (1 + self.scenario.discount_rate)**(1/12) - 1
        buy_npv = FinancialMetrics.calculate_npv(disc_rate_monthly, cfs)
        
        return buy_irr_annual, buy_npv

class RentSimulator:
    def __init__(self, scenario: Scenario, apartment: Apartment, owner_monthly_series: List[float], upfront_owner_cash: float):
        self.scenario = scenario
        self.apartment = apartment
        self.owner_monthly_series = owner_monthly_series
        self.upfront_owner_cash = upfront_owner_cash
        self.hold_months = int(scenario.hold_years * 12)

    def simulate(self) -> RentSimulationResult:
        inv_return_monthly = (1 + self.scenario.investment_return)**(1/12) - 1
        investment_account = self.upfront_owner_cash
        monthly_rents = []
        
        for m in range(1, self.hold_months + 1):
            year_idx = (m - 1) // 12
            current_rent = self.apartment.rent_monthly * (1 + self.apartment.rent_inflation)**year_idx
            monthly_rents.append(current_rent)
            
            investment_account *= (1 + inv_return_monthly)
            
            # Invest the difference
            if m - 1 < len(self.owner_monthly_series):
                savings = self.owner_monthly_series[m-1] - current_rent
                if savings > 0:
                    investment_account += savings
                
        # Sanity Checks
        if self.scenario.investment_return > 0 and self.upfront_owner_cash > 0:
            assert investment_account >= self.upfront_owner_cash, "Renter account must grow if pure return > 0"
            if self.owner_monthly_series and min(self.owner_monthly_series) > max(monthly_rents) * 2:
                expected_min_growth = self.upfront_owner_cash * (1 + self.scenario.investment_return)**self.scenario.hold_years
                assert investment_account > expected_min_growth, "Renter should have invested extra monthly cash"
                
        rent_first_year_avg = float(np.mean(monthly_rents[:12])) if len(monthly_rents) >= 12 else float(np.mean(monthly_rents)) if monthly_rents else 0.0
        
        return RentSimulationResult(
            rent_monthly_first_year_avg=rent_first_year_avg,
            rent_monthly_avg=float(np.mean(monthly_rents)) if monthly_rents else 0.0,
            rent_net_worth_end=investment_account,
            _monthly_rents=monthly_rents
        )
