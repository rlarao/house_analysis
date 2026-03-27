import math
from typing import List, Optional

class MortgageCalculator:
    @staticmethod
    def monthly_payment(principal: float, annual_rate: float, term_years: int) -> float:
        if principal <= 0: return 0.0
        if annual_rate == 0: return principal / (term_years * 12)
        r = annual_rate / 12.0
        n = term_years * 12
        return principal * (r * (1 + r)**n) / ((1 + r)**n - 1)

    @staticmethod
    def balance_after_months(principal: float, annual_rate: float, term_years: int, months: int) -> float:
        if months == 0: return principal
        if principal <= 0: return 0.0
        n_total = term_years * 12
        if months >= n_total: return 0.0
        if annual_rate == 0.0: return max(0.0, principal - (principal / n_total) * months)
        
        r = annual_rate / 12.0
        pmt = MortgageCalculator.monthly_payment(principal, annual_rate, term_years)
        balance = principal * (1 + r)**months - pmt * ((1 + r)**months - 1) / r
        return max(0.0, balance)

class FinancialMetrics:
    @staticmethod
    def calculate_npv(rate: float, cashflows: List[float]) -> float:
        return sum(c / (1 + rate)**i for i, c in enumerate(cashflows))

    @staticmethod
    def calculate_irr(cashflows: List[float]) -> Optional[float]:
        """Calculate internal rate of return using secant method."""
        if not cashflows:
            return None
            
        # Sign pattern check: IRR requires at least one negative and one positive cashflow
        pos = any(c > 0 for c in cashflows)
        neg = any(c < 0 for c in cashflows)
        if not (pos and neg):
            return None
            
        r_guess = 0.01
        for _ in range(100):
            # Clamp r_guess to a reasonable monthly range [-90%, 100%]
            r_guess = max(-0.9, min(r_guess, 1.0))
                
            try:
                npv_val = FinancialMetrics.calculate_npv(r_guess, cashflows)
                d_npv = sum(-i * c / (1 + r_guess)**(i+1) for i, c in enumerate(cashflows) if i > 0)
                
                if abs(d_npv) < 1e-15: 
                    break
                
                r_next = r_guess - npv_val / d_npv
                if abs(npv_val) < 1e-4: # Satisfactory convergence
                    return r_guess
                r_guess = r_next
            except (OverflowError, ZeroDivisionError):
                break
        
        return None

class SmartFormatter:
    @staticmethod
    def format_value(val: float) -> str:
        """
        Smart rounding:
        - If >= 10,000, round to nearest 1,000 and suffix with 'k'
        - Otherwise, round to nearest integer.
        """
        if abs(val) >= 10000:
            rounded = int(round(abs(val) / 1000.0))
            sign = "-" if val < 0 else ""
            return f"{sign}{rounded}k"
        else:
            return f"{int(round(float(val)))}"
