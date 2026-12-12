# Indian Grid-Equipment Acquisition Study

A public-information study of Indian listed grid-equipment companies (transformers, switchgear, cables and related suppliers). It screens the sector, selects candidates, and tests whether a hypothetical investment in the top-ranked company could clear a private-equity return hurdle.

> Research snapshot: December 2026. Fiscal years end in March. Amounts are INR crore unless stated. The fund is fictional and the transaction is hypothetical. This is not investment advice and is not evidence that any company is for sale.

## The question

A fictional ₹8,000 crore mid-market fund wants a five-year investment in Indian grid equipment. Its preferences are ₹1,000–5,000 crore enterprise value, ₹500–1,500 crore of equity, control where possible, and at least a 20% gross IRR. Which listed companies deserve deeper work, and does any of them clear the hurdle at today's prices?

## Headline findings

1. **Screening.** 39 discovery names narrowed to 29 companies with source-backed FY22–FY26 financials. 26 of these were eligible for scoring after three documented exclusions, and 16 sit in the size-qualified acquisition pool.
2. **Shilchar Technologies ranked first in the pool on both screens.** It scored 78.0 on growth and profitability and 80.8 on cash and capital efficiency, with an FY26 operating EBITDA margin of 29.2%.
3. **A good company was not a good entry.** A modelled 18% minority stake bought at the 17 November 2026 price (₹3,402.35) plus an assumed 15% premium gives gross five-year IRRs of **−23.0% / −7.4% / +12.4%** in the Bear / Analyst Base / Bull cases. All three are below the 20% hurdle. The maximum entry prices that would deliver 20% in those cases are ₹383, ₹1,038 and ₹2,806 per share.
4. **Valuation gap.** The Analyst Base DCF supports about ₹772 crore of operating EV, against a market-implied EV of about ₹3,400 crore. A reverse DCF shows what the market price needs: a 5.7% WACC, or 13.4% perpetual growth, or roughly 70 extra points of sales growth every year from FY28 to FY31. Each of these is outside a defensible range.
5. **Recommendation.** No capital commitment under the evidenced cases. Indo Tech Transformers and Dynamic Cables stay on a conditional watch list. Indo Tech's open items are promoter share pledges and expansion funding. Dynamic Cables' open item is cash conversion.

## Approach

| Stage | What was done | Where |
|---|---|---|
| Universe | Built a 39-name discovery list. Classified 29 companies into benchmarks and an acquisition pool by size and business fit. | `data/company_master.csv`, `data/analytical_universe.csv`, `data/acquisition_pool.csv` |
| Financial data | Hand-collected FY22–FY26 statements from annual reports and exchange filings into one CSV per company. Each row records its source document and page. | `data/raw/financials/companies/` |
| Pipeline | Built and validated a 137-row financial master, annual metrics (EBITDA, NOPAT, broad ROIC, cash conversion, FCF proxy), five-year summaries and comparability flags. | `src/`, `data/processed/` |
| Screening | Ran two percentile screens. Screen A covers growth, margin, margin stability and leverage. Screen B covers ROIC, OCF/EBITDA, FCF/EBITDA and working-capital intensity. Weight and exclusion sensitivities are included. | `src/build_financial_screens.py`, `data/processed/financial_screening_*.csv` |
| Diligence | Wrote an evidence register and a red/amber/green matrix for the three shortlisted companies. Primary filings are kept separate from secondary or management claims. | `data/diligence/` |
| Valuation | Built a three-scenario operating model (FY27–FY31) feeding a DCF, trading comparables, an equity bridge and a reverse DCF. | `models/shilchar_operating_and_valuation_model.xlsx` |
| Returns | Built a minority-stake entry and exit model covering the SEBI open-offer threshold, IRR and MOIC, maximum entry price and sensitivities. | `models/shilchar_minority_returns_model.xlsx` |

Method detail and known limits are in [docs/methodology.md](docs/methodology.md).

## Screening results: acquisition pool, top six

| Company | Screen A rank | Screen B rank |
|---|---|---|
| Shilchar Technologies | 1 | 1 |
| Marsons | 2 | 14 |
| Advait Energy Transitions | 3 | 4 |
| Yash Highvoltage | 4 | 7 |
| V-Marc India | 5 | 3 |
| Indo Tech Transformers | 6 | 2 |

Marsons' Screen A rank is driven by revenue growth from a very small base. Its Screen B rank shows that the growth has not yet produced cash. Scores rank historical financial quality within this set. They say nothing about availability, price or return.

## Reproduce

The pipeline uses only the Python standard library (3.10 or later).

```sh
python src/build_financial_master.py
python src/build_company_metrics.py
python src/build_company_summary.py
python src/build_financial_screens.py

python src/validate_financial_master.py
python src/validate_company_metrics.py
python src/validate_company_summary.py
python src/validate_company_comparability.py
python src/validate_financial_screens.py
python -m unittest discover -s tests
```

Rebuilding reproduces every file in `data/processed/` exactly. The validators check the master against each company file, recompute every metric and score, and confirm the fixed screening population. `sql/schema.sql` contains an optional PostgreSQL schema for the same data, and `sql/example_queries.sql` has example queries. The CSVs remain the source of truth.

## Repository layout

```
data/
  company_master.csv, analytical_universe.csv, acquisition_pool.csv
  raw/financials/companies/   one source-cited CSV per company
  raw/financials/             comparability notes, screening exclusions, pilot regression set
  processed/                  financial master, metrics, summaries, flags, screen outputs
  diligence/                  evidence register and candidate matrix
models/                       Excel operating, valuation and returns models
src/                          build and validation scripts
sql/                          PostgreSQL schema and example queries
tests/                        screening-rule unit tests
docs/methodology.md
```

## Limits

- Historical figures are mostly standalone company-level and come from public filings. Gaps and restatements are left visible, not filled.
- ROIC is a broad screening proxy. The FCF proxy is operating cash flow less cash capex, not cash available to an investor.
- The WACC (15.1%, using an assumed beta of 1.15) and the exit multiples are analyst assumptions, tested through sensitivities rather than measured.
- Nothing here shows seller willingness, financing or an available block of shares.
- Third-party reports are linked rather than redistributed. Market prices are dated and are not live quotes.

## Author

Kalash Singh Parmar
