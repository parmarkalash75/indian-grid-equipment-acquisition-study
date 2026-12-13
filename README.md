# Indian Grid-Equipment Acquisition Study

**Shilchar Technologies ranked first of 16 acquisition candidates on both financial screens of Indian grid-equipment suppliers. But its market price needs about 6.6 times the cash flow my base case supports, and an 18% stake bought at that price returns −7.4% a year against a 20% hurdle. The recommendation is not to invest.**

A public-information study of Indian listed grid-equipment companies (transformers, switchgear, cables and related suppliers). It screens the sector, selects candidates, and tests whether a hypothetical investment in the top-ranked company could clear a private-equity return hurdle.

> Research snapshot: December 2026. Fiscal years end in March. Amounts are INR crore unless stated. The fund mandate is one I defined for this study and the transaction is hypothetical. This is not investment advice and is not evidence that any company is for sale.

**[One-page case study (PDF)](docs/case_study.pdf)** · **[Valuation model](models/shilchar_operating_and_valuation_model.xlsx)** · **[Returns model](models/shilchar_minority_returns_model.xlsx)** · **[Methodology](docs/methodology.md)**

## The question

A hypothetical ₹8,000 crore mid-market fund wants a five-year investment in Indian grid equipment. Its preferences are ₹1,000–5,000 crore enterprise value, ₹500–1,500 crore of equity, control where possible, and at least a 20% gross IRR. Which listed companies deserve deeper work, and does any of them clear the hurdle at today's prices?

![Screening funnel](docs/images/funnel.png)

## Headline findings

1. **What you would have to believe.** The Analyst Base DCF supports about ₹772 crore of operating EV, against a dated market-implied EV of about ₹3,889 crore. A reverse DCF shows what the market price needs: a 5.7% WACC, or 13.4% perpetual growth, or roughly 70 extra points of sales growth every year from FY28 to FY31. Holding everything else fixed, it would need FY32 free cash flow of about ₹820 crore, 6.6 times the Analyst Base ₹124 crore. Each of these is outside a defensible range. Even the most generous corner of the WACC/growth grid (13.1% WACC, 4% growth) gives ₹1,006 crore, about a quarter of the market EV, so the conclusion does not rest on the assumed beta.
2. **Screening.** 39 discovery names narrowed to 29 companies with source-backed FY22–FY26 financials. 26 of these were eligible for scoring after three documented exclusions, and 16 sit in the size-qualified acquisition pool.
3. **Shilchar Technologies ranked first in the pool on both screens.** It scored 78.0 on growth and profitability and 80.8 on cash and capital efficiency. Revenue grew from ₹180 crore in FY22 to ₹652 crore in FY26 (a 38% CAGR), and the FY26 operating EBITDA margin was 29.2%. Definitions for these and other headline numbers are in the table below.
4. **A good company was not a good entry.** A modelled 18% minority stake bought at the 17 November 2026 price (₹3,402.35) plus an assumed 15% premium gives gross five-year IRRs of **−23.0% / −7.4% / +12.4%** in the Bear / Analyst Base / Bull cases. All three are below the 20% hurdle. The maximum entry prices that would deliver 20% in those cases are ₹383, ₹1,038 and ₹2,806 per share.
5. **Recommendation.** No capital commitment under the evidenced cases. Indo Tech Transformers and Dynamic Cables stay on a conditional watch list. Indo Tech's open items are promoter share pledges and expansion funding. Dynamic Cables' open item is cash conversion.

![Valuation gap](docs/images/valuation_gap.png)

![Maximum entry price](docs/images/entry_price.png)

### Shilchar's headline numbers and how each is defined

| Number | Value | Definition |
|---|---|---|
| Revenue growth | 38% a year | CAGR, FY22 to FY26 |
| Revenue growth (Screen A input) | 28% a year | Annualised, FY24 to FY26 |
| ROIC (Screen B input) | 49% | Broad proxy, NOPAT over average equity plus debt less cash, averaged FY24 to FY26 |
| ROIC, latest year | 35% | Same proxy, FY26 only |
| Operating EBITDA margin | 29.2% | FY26, excluding other income |
| Analyst Base DCF operating EV | ₹772 crore | Rolled forward to 17 Nov 2026 |
| Market-implied EV | ₹3,889 crore | Cash-only proxy: market capitalisation at the 17 Nov 2026 close less cash |
| Gross IRR, 18% stake | −23.0% / −7.4% / +12.4% | Bear / Analyst Base / Bull, before sponsor-level taxes |

### Why a minority stake, when the mandate prefers control

Shilchar's promoters held 62.1% in September 2026, so a control deal needs a willing promoter seller. Buying 25% or more would trigger a SEBI open offer for a further 26% of the company, which adds a second, larger cheque at a premium. The modelled case therefore tests an 18% stake below that threshold. A control deal would put a larger premium on the same evidenced cash flows, so it would not close the gap.

## Approach

| Stage | What was done | Where |
|---|---|---|
| Universe | Built a 39-name discovery list. Classified 29 companies into benchmarks and an acquisition pool by size and business fit. | `data/company_master.csv`, `data/analytical_universe.csv`, `data/acquisition_pool.csv` |
| Financial data | Collected FY22–FY26 statements from annual reports and exchange filings into one CSV per company. Each row records its source document and page. | `data/raw/financials/companies/` |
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
| Marsons ⚑ | 2 | 14 |
| Advait Energy Transitions | 3 | 4 |
| Yash Highvoltage | 4 | 7 |
| V-Marc India | 5 | 3 |
| Indo Tech Transformers | 6 | 2 |

⚑ Growth from a sub-₹50 crore revenue base. Marsons' Screen A rank is driven by revenue growth from a very small base (₹6.5 crore in FY24 to ₹245 crore in FY26). Its Screen B rank shows that the growth has not yet produced cash, and it was dropped at the qualitative stage. Scores rank historical financial quality within this set. They say nothing about availability, price or return.

![Screening scores](docs/images/screening.png)

![Shilchar history](docs/images/shilchar_history.png)

## Inside the models

Scenario forecasts (Bear, Analyst Base, Bull) from the operating model:

![Operating scenarios](docs/images/model-operating-scenarios.png)

DCF enterprise value across WACC and perpetual growth, and the reverse DCF that solves for the market price one driver at a time:

![DCF sensitivity](docs/images/model-dcf-sensitivity.png)

![Reverse DCF](docs/images/model-reverse-dcf.png)

Returns sensitivities from the minority-stake model:

![Returns sensitivities](docs/images/model-returns-sensitivities.png)

## Reproduce

The data pipeline uses only the Python standard library (3.10 or later). The charts and the model consistency test also need `pip install -r requirements.txt` (matplotlib, openpyxl); without openpyxl that test is skipped.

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

python src/make_charts.py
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
tests/                        screening-rule and model-consistency tests
docs/
  methodology.md, case_study.pdf, images/   charts and model screenshots
```

## Limits

- Historical figures are mostly standalone company-level and come from public filings. Gaps and restatements are left visible, not filled.
- ROIC is a broad screening proxy. The FCF proxy is operating cash flow less cash capex, not cash available to an investor.
- The WACC (15.1%, using an assumed beta of 1.15) and the exit multiples are analyst assumptions, tested through sensitivities rather than measured. The beta has not been cross-checked against peer regressions; the WACC/growth grid shows the conclusion holds across 13.1–17.1%.
- The returns model carries FY31 forecast inputs from the operating model as values, not live links, so it opens on its own. `tests/test_model_consistency.py` confirms the copies match.
- Nothing here shows seller willingness, financing or an available block of shares.
- Third-party reports are linked rather than redistributed. Market prices are dated and are not live quotes.

## Licence

Code and the author's own text, charts and models: MIT (see `LICENSE`). Company filings and third-party reports are linked, not redistributed.

## Author

Kalash Singh Parmar
