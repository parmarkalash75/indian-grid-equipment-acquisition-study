-- Source facts, comparability judgments and calculated outputs stay separate.
-- Run inside one loader transaction. A stable surrogate company_id joins tables;
-- ISIN is the unique listed-security identifier used to match source snapshots.
CREATE TABLE IF NOT EXISTS companies (
    company_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    isin TEXT NOT NULL UNIQUE,
    company_name TEXT NOT NULL UNIQUE,
    in_analytical_universe BOOLEAN NOT NULL,
    in_acquisition_pool BOOLEAN NOT NULL,
    CONSTRAINT pool_is_analytical CHECK (NOT in_acquisition_pool OR in_analytical_universe),
    nse_symbol TEXT,
    bse_scrip_code TEXT,
    subsector TEXT,
    universe_role TEXT,
    listing_type TEXT,
    business_summary TEXT,
    market_cap_cr NUMERIC(24,10),
    enterprise_value_cr NUMERIC(24,10),
    promoter_holding_pct NUMERIC(24,10),
    primary_source TEXT,
    verification_status TEXT,
    notes TEXT,
    market_data_date DATE,
    promoter_data_period DATE,
    market_data_source TEXT,
    role_reason TEXT,
    enterprise_value_data_date DATE,
    enterprise_value_source TEXT
);

-- Raw financial facts and provenance: one row per company and fiscal year.
CREATE TABLE IF NOT EXISTS annual_financials (
    company_id BIGINT NOT NULL REFERENCES companies(company_id),
    financial_year SMALLINT NOT NULL CHECK (financial_year BETWEEN 2000 AND 2099),
    revenue NUMERIC(24,10) NOT NULL,
    other_income NUMERIC(24,10) NOT NULL,
    ebitda NUMERIC(24,10) NOT NULL,
    depreciation NUMERIC(24,10) NOT NULL,
    ebit NUMERIC(24,10) NOT NULL,
    finance_cost NUMERIC(24,10) NOT NULL,
    pbt NUMERIC(24,10) NOT NULL,
    pat NUMERIC(24,10) NOT NULL,
    income_tax_expense NUMERIC(24,10) NOT NULL,
    total_assets NUMERIC(24,10) NOT NULL,
    total_equity NUMERIC(24,10) NOT NULL,
    total_debt NUMERIC(24,10) NOT NULL,
    cash_and_equivalents NUMERIC(24,10) NOT NULL,
    trade_receivables NUMERIC(24,10) NOT NULL,
    inventory NUMERIC(24,10) NOT NULL,
    trade_payables NUMERIC(24,10) NOT NULL,
    operating_cash_flow NUMERIC(24,10) NOT NULL,
    capital_expenditure NUMERIC(24,10) NOT NULL,
    currency TEXT NOT NULL,
    unit TEXT NOT NULL,
    source_document TEXT NOT NULL,
    source_page TEXT NOT NULL,
    verification_status TEXT NOT NULL,
    PRIMARY KEY (company_id, financial_year)
);

-- Source-backed comparability metadata; TRUE/FALSE/UNCERTAIN is kept
-- as three-state text so uncertainty is not mistaken for FALSE or SQL NULL.
CREATE TABLE IF NOT EXISTS annual_comparability (
    company_id BIGINT NOT NULL,
    financial_year SMALLINT NOT NULL,
    scope_basis TEXT NOT NULL,
    exceptional_item_flag TEXT NOT NULL CHECK (exceptional_item_flag IN ('TRUE', 'FALSE', 'UNCERTAIN')),
    exceptional_item_amount_cr NUMERIC(24,10),
    discontinued_operations_flag TEXT NOT NULL CHECK (discontinued_operations_flag IN ('TRUE', 'FALSE', 'UNCERTAIN')),
    segment_mix_flag TEXT NOT NULL CHECK (segment_mix_flag IN ('TRUE', 'FALSE', 'UNCERTAIN')),
    accounting_transition_flag TEXT NOT NULL CHECK (accounting_transition_flag IN ('TRUE', 'FALSE', 'UNCERTAIN')),
    restated_history_flag TEXT NOT NULL CHECK (restated_history_flag IN ('TRUE', 'FALSE', 'UNCERTAIN')),
    ebitda_adjustment_cr NUMERIC(24,10),
    adjustment_reason TEXT,
    tax_etr_comparability_flag TEXT NOT NULL CHECK (tax_etr_comparability_flag IN ('TRUE', 'FALSE', 'UNCERTAIN')),
    tax_etr_exclusion_reason TEXT,
    roic_adjustment_review_flag TEXT NOT NULL CHECK (roic_adjustment_review_flag IN ('TRUE', 'FALSE', 'UNCERTAIN')),
    roic_adjustment_review_note TEXT,
    comparability_note TEXT,
    PRIMARY KEY (company_id, financial_year),
    FOREIGN KEY (company_id, financial_year) REFERENCES annual_financials(company_id, financial_year)
);

-- Calculated annual metrics. Revenue, EBITDA and OCF remain only in
-- annual_financials; the processed CSV repeats them for convenience.
CREATE TABLE IF NOT EXISTS annual_metrics (
    company_id BIGINT NOT NULL,
    financial_year SMALLINT NOT NULL,
    operating_ebit_proxy NUMERIC(24,10),
    reported_effective_tax_rate NUMERIC(24,10),
    screening_tax_rate NUMERIC(24,10),
    screening_tax_rate_method TEXT,
    eligible_tax_year_count INTEGER,
    nopat NUMERIC(24,10),
    nopat_margin NUMERIC(24,10),
    invested_capital NUMERIC(24,10),
    average_invested_capital NUMERIC(24,10),
    roic NUMERIC(24,10),
    invested_capital_turnover NUMERIC(24,10),
    ebitda_margin NUMERIC(24,10),
    ebit_margin NUMERIC(24,10),
    pat_margin NUMERIC(24,10),
    net_debt NUMERIC(24,10),
    net_debt_to_ebitda NUMERIC(24,10),
    operating_working_capital NUMERIC(24,10),
    working_capital_to_revenue NUMERIC(24,10),
    operating_cash_flow_margin NUMERIC(24,10),
    operating_cash_flow_to_ebitda NUMERIC(24,10),
    fcf_proxy NUMERIC(24,10),
    fcf_to_ebitda NUMERIC(24,10),
    capex_to_revenue NUMERIC(24,10),
    receivable_days NUMERIC(24,10),
    working_capital_absorption NUMERIC(24,10),
    receivables_growth_minus_revenue_growth NUMERIC(24,10),
    inventory_growth_minus_revenue_growth NUMERIC(24,10),
    cash_conversion_margin_gap NUMERIC(24,10),
    revenue_growth_yoy NUMERIC(24,10),
    PRIMARY KEY (company_id, financial_year),
    FOREIGN KEY (company_id, financial_year) REFERENCES annual_financials(company_id, financial_year)
);

-- Derived company-level screening summaries; blanks are SQL NULL.
CREATE TABLE IF NOT EXISTS company_summaries (
    company_id BIGINT PRIMARY KEY REFERENCES companies(company_id),
    latest_revenue NUMERIC(24,10),
    revenue_cagr_fy22_fy26 NUMERIC(24,10),
    latest_ebitda_margin NUMERIC(24,10),
    avg_ebitda_margin_3y NUMERIC(24,10),
    ebitda_margin_change_fy22_fy26 NUMERIC(24,10),
    latest_pat_margin NUMERIC(24,10),
    latest_net_debt_to_ebitda NUMERIC(24,10),
    latest_working_capital_to_revenue NUMERIC(24,10),
    avg_working_capital_to_revenue_3y NUMERIC(24,10),
    avg_fcf_to_ebitda_3y NUMERIC(24,10),
    latest_fcf_proxy NUMERIC(24,10),
    cumulative_fcf_proxy_5y NUMERIC(24,10),
    available_history_year_count SMALLINT,
    aggregate_operating_cash_flow_to_ebitda NUMERIC(24,10),
    aggregate_fcf_to_ebitda NUMERIC(24,10),
    latest_roic NUMERIC(24,10),
    avg_roic_3y NUMERIC(24,10),
    latest_nopat_margin NUMERIC(24,10),
    latest_invested_capital_turnover NUMERIC(24,10),
    latest_capex_to_revenue NUMERIC(24,10),
    avg_operating_cash_flow_to_ebitda_3y NUMERIC(24,10)
);

-- Review decisions affect future scoring eligibility, not research data.
CREATE TABLE IF NOT EXISTS screening_exclusions (
    company_id BIGINT PRIMARY KEY REFERENCES companies(company_id),
    screen_a_excluded BOOLEAN NOT NULL,
    screen_b_excluded BOOLEAN NOT NULL,
    exclusion_code TEXT NOT NULL,
    decision_id TEXT NOT NULL CHECK (decision_id ~ '^[0-9]{3}$'),
    reentry_condition TEXT NOT NULL
);
