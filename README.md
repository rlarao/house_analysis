# Texas Rent-vs-Buy Scenario Engine

A high-fidelity Python quantitative tool for comparing single-family home ownership vs. renting in Texas. This engine accounts for the specific high property tax environment of Texas and provides detailed decision support through cashflow simulations.

## Project Structure

```text
.
├── main.py              # Entry point: Loads data and runs simulations
├── src/
│   ├── models.py        # Core dataclasses (House, Apartment, Scenario)
│   ├── simulators.py    # Buy/Rent cashflow logic
│   ├── engine.py        # Cross-evaluation orchestration
│   ├── utils.py         # Financial math (Mortgage, IRR, NPV)
│   └── visualizer.py    # Plotting logic
├── data/                # JSON Input Files
│   ├── houses/          # Per-house configurations
│   ├── apartments/      # Rental options
│   └── scenarios/       # Macroeconomic assumptions
└── plots/               # Generated analytical visualizations
```

## Input Models

### 1. House (`data/houses/*.json`)
Defines the physical asset and its carrying costs.
- `purchase_price`: Total list price ($).
- `tax_rate`: Annual effective property tax rate (e.g., `0.022` for 2.2%).
- `hoa_annual`: Yearly HOA fees.
- `insurance_annual`: Yearly hazard insurance.
- `maintenance_pct`: Annual maintenance budget as a % of home value (Default: 0.01).
- `tax_growth_mode`: `"value_linked"` (assessments track price) or `"flat"`.

### 2. Apartment (`data/apartments/*.json`)
Defines the rental alternative.
- `rent_monthly`: Starting monthly rent.
- `rent_inflation`: Yearly % increase in rent.

### 3. Scenario (`data/scenarios/*.json`)
Defines the financial and macro variables of the hold period.
- `annual_rate`: Mortgage interest rate (e.g., `0.065`).
- `loan_term_years`: 15 or 30.
- `hold_years`: Horizon to evaluate (e.g., 5, 7, 10).
- `appreciation_rate`: Annual home value growth.
- `investment_return`: Opportunity cost / Renter's ROI (7% default).
- `roommate_income_monthly`: Monthly income from renting a room (BUY case only).
- `relo_closing_reimbursed`: Toggle for employer relocation benefits.

## Operational Logic

### Buy Side
1.  **Upfront**: Calculates Down Payment + Closing Costs (net of builder incentives and relocation reimbursements).
2.  **Monthly**: Sums Mortgage (P&I), Property Taxes (calculated monthly based on `tax_growth_mode`), HOA, Insurance, and Maintenance, then subtracts Roommate Income.
3.  **Terminal**: Calculates terminal home value, subtracts selling costs (typically ~7%) and the remaining mortgage balance to find the **Net Sale Proceeds**.

### Rent Side ("Invest the Difference")
1.  **Upfront**: The renter starts with an investment account equal to the total upfront cash spent by the buyer.
2.  **Monthly**: The account grows at the `investment_return`. If the owner's monthly all-in cost is higher than a month's rent, the difference is added to the investment account.
3.  **Terminal**: The total value of this account is the Renter's Net Worth.

## Key Metrics
- **Delta Net Worth**: (Net Sale Proceeds) - (Renter Investment Account at end of hold). Positive means buying was more profitable.
- **Buy IRR**: The annualized internal rate of return on the buyer's cashflows.
- **Breakeven Year**: The first year where Buy Net Worth surpasses Rent Net Worth.

## Usage

Place your JSON configurations in the corresponding `data/` subdirectories and run:

```bash
uv run main.py
```

Results will be printed to the terminal as a sorted leaderboard, and analytical plots (`plot_a`, `plot_b`, `plot_c`) will be generated in the root directory.
