# Methodology

## 1. Universe

The discovery list holds 39 Indian listed companies in grid and electrical equipment. 29 of them have enough comparable public filings to form the analytical universe. Each is classified as a benchmark (too large, or a reference peer) or as a member of the 16-company acquisition pool. Pool membership uses the fund's ₹1,000–5,000 crore enterprise-value preference and business fit. `data/analytical_universe.csv` and `data/acquisition_pool.csv` record each classification.

## 2. Financial data

- Each company has one raw CSV in `data/raw/financials/companies/`. Each row is one company-year and has a 25-field schema.
- The fields are revenue, operating EBITDA inputs, depreciation, finance cost, PBT, tax, PAT, borrowings, cash, equity, working-capital items, operating cash flow and cash capex.
- Every row also records its source document and page.
- Conventions:
  - Financial years end in March, and amounts are INR crore.
  - Figures are standalone unless noted.
  - Operating EBITDA excludes other income.
  - EBIT is PBT plus finance cost.
  - Debt is current plus non-current borrowings, excluding leases.
  - Capex is cash purchases of property, plant and equipment.
- Missing years and accounting transitions are left blank and flagged, not estimated.

`src/build_financial_master.py` combines the company files into `data/processed/company_financials.csv`, which has 137 company-years. It rejects duplicate keys and any schema drift. `src/validate_financial_master.py` checks that the master matches every source file exactly.

## 3. Metrics and comparability

`src/build_company_metrics.py` calculates annual metrics:

- growth, EBITDA margin
- NOPAT, using each company's median effective tax rate where at least three stable eligible years exist, and a 25.17% fallback otherwise
- a broad ROIC proxy (NOPAT over average invested capital, defined as equity plus debt less cash)
- OCF/EBITDA
- FCF proxy (OCF less cash capex)
- working capital as a share of revenue

`src/build_company_summary.py` produces three-year averages and aggregates. `data/raw/financials/comparability_metadata.csv` records judgement flags for each company-year: segment mix, exceptional items, accounting transitions and capex classification. These flags carry through to the processed outputs, and they are shown next to the scores rather than used to adjust them.

The pipeline was first built on a five-company, 25-row pilot set (`pilot_financials.csv`). It is kept as a regression control. The pilot outputs must stay unchanged when the full universe is processed.

## 4. Screening

Two screens rank the 26 eligible companies with weighted percentile scores (ties averaged, direction set per metric):

| Screen | Metrics (baseline weights) |
|---|---|
| A: growth and operating profitability | FY24–FY26 revenue growth 30%, FY26 EBITDA margin 30%, three-year margin range 20% (lower is better), FY26 net debt / EBITDA 20% (lower is better) |
| B: cash and capital efficiency | Three-year average ROIC proxy 35%, aggregate OCF/EBITDA 20%, aggregate FCF proxy/EBITDA 25%, working capital / revenue 20% (lower is better) |

Three companies are excluded from scoring and listed in `screening_exclusions.csv` with a re-entry condition. The reasons are unresolved data quality, a structural break after insolvency, and too short a comparable history. Their data stays in the master. `financial_screening_scenarios.csv` reruns the screens with equal weights, tilted weights and changed populations. Shilchar stays first or second in every Screen A scenario and first in every Screen B scenario. The scores describe historical financial quality only. Percentile scoring does not filter out very small bases: Marsons ranks second in the pool on Screen A because revenue rose from ₹6.5 crore in FY24 to ₹245 crore in FY26, while its Screen B rank is 14th. It was removed at the qualitative stage rather than by changing the screen.

## 5. Diligence

The three shortlisted companies (Shilchar Technologies, Indo Tech Transformers, Dynamic Cables) have an evidence register, `data/diligence/candidate_evidence.csv`. Each claim is tagged as historical fact, management statement, project calculation or assumption, with its date and source. Secondary-aggregator claims without a primary filing behind them are not used. `candidate_matrix.csv` turns the evidence into a red/amber/green view across six areas: business quality, valuation, cash flow and reinvestment, transaction affordability, ownership and governance, and evidence confidence.

## 6. Valuation model (Shilchar)

`models/shilchar_operating_and_valuation_model.xlsx` contains the following, with a Guide sheet first.

- **Operating model.** Bear, Analyst Base and Bull cases for FY27–FY31, built from revenue growth, margin path, working-capital days and an announced ₹120 crore expansion programme. A case selector drives the live summary. The original management-target case is kept separately for reference.
- **DCF.**
  - The valuation date is 30 September 2026, with a mid-period convention, rolled forward to 17 November.
  - WACC is 15.09%, using an assumed beta of 1.15, a 7% equity risk premium and a 7.04% government yield. Terminal growth is 3%.
  - The Analyst Base gives about ₹758 crore of operating EV at the anchor date and ₹772 crore after rollforward.
  - The WACC/growth grid spans about ₹607–1,006 crore.
- **Comparables and reconciliation.** Dated EV/EBITDA for listed peers, an equity bridge, and exit-multiple cross-checks.
- **Reverse DCF.** Each driver is changed on its own to find the value that matches the market-implied EV:
  - WACC alone would have to fall to about 5.7%.
  - Terminal growth alone would have to reach about 13.4%.
  - Sales growth alone would need about 70 extra points a year from FY28 to FY31.
  - Holding everything else fixed, FY32 free cash flow would need to be about ₹820 crore, 6.6 times the Analyst Base ₹124 crore.
  - None of these is credible on its own, so the market price assumes far more than the evidence supports.
  - The highest value anywhere on the WACC/growth grid (13.1% WACC, 4% growth) is ₹1,006 crore, about a quarter of the market-implied EV. A lower beta would raise the DCF but not close that gap.

## 7. Returns model (Shilchar)

`models/shilchar_minority_returns_model.xlsx` tests an 18% non-controlling stake. The size stays below the 25% SEBI open-offer trigger.

- **Entry.** The entry price is the 17 November 2026 close of ₹3,402.35 plus an assumed 15% premium.
- **Exit.**
  - Exit is in FY32, at an analyst EV/EBITDA multiple applied to each operating case, with exit net debt, dilution and fees.
  - IRR and MOIC are computed from dated cash flows.
  - The maximum entry price solves for a 20% gross IRR.
- **Results.** The IRR is −23.0%, −7.4% and +12.4% in the Bear, Analyst Base and Bull cases. The 20% maximum entry prices are ₹383, ₹1,038 and ₹2,806 per share.
- **Why a minority stake.** Promoters held 62.1% of Shilchar in September 2026, so control needs a willing promoter seller. Under SEBI's takeover rules, buying 25% or more triggers an open offer for at least a further 26%, which adds a second, larger cheque at a premium. The test therefore uses an 18% stake, and a control premium would only widen the gap.
- **Inputs carried as values.** FY31 revenue and EBITDA for each case are copied from the operating model onto the References sheet as values rather than cross-workbook links. This keeps the file self-contained and stops it changing silently if the operating model is edited. `tests/test_model_consistency.py` checks that the copies still equal the operating model's results.
- **Checks.** Sensitivity tables cover the premium, the exit multiple and the exit net debt. A Checks sheet confirms the arithmetic.

## 8. Known limits

- Historical OCF does not fully reconcile to the simplified operating-cash build. The residual is about ₹14–21 crore a year in FY23–FY26.
- Project-only capex, commissioning dates and sustainable maintenance capex are not disclosed.
- The beta and exit multiples are assumptions, and sensitivity tables give context but do not settle them.
- Indo Tech's promoter share pledges and expansion funding, and Dynamic Cables' receivables and vendor financing, need private diligence.
- Passing validators proves the arithmetic and data consistency. It does not prove that every source transcription is correct.
