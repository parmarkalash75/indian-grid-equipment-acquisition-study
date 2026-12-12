-- 1. Latest available revenue and EBITDA margin for every analytical company.
-- DISTINCT ON retains the first (newest) annual row for each company.
SELECT DISTINCT ON (c.company_id)
       c.company_name, f.financial_year, f.revenue, m.ebitda_margin
FROM companies AS c
JOIN annual_financials AS f USING (company_id)
JOIN annual_metrics AS m USING (company_id, financial_year)
WHERE c.in_analytical_universe
ORDER BY c.company_id, f.financial_year DESC;

-- 2. FY26 ROIC and operating cash conversion for the 16-company acquisition pool.
-- A NULL ROIC is an unavailable measure, not zero.
SELECT c.company_name, m.roic, m.operating_cash_flow_to_ebitda,
       m.fcf_to_ebitda
FROM companies AS c
JOIN annual_metrics AS m USING (company_id)
WHERE c.in_acquisition_pool AND m.financial_year = 2026
ORDER BY c.company_name;

-- 3. Combine calculated results with source-backed comparability metadata.
-- Yash's FY26 cyber-fraud item is flagged; this query makes no adjustment.
SELECT c.company_name, m.financial_year, m.ebitda_margin,
       q.exceptional_item_flag, q.exceptional_item_amount_cr,
       q.comparability_note
FROM companies AS c
JOIN annual_metrics AS m USING (company_id)
JOIN annual_comparability AS q USING (company_id, financial_year)
WHERE c.company_name = 'Yash Highvoltage Ltd' AND m.financial_year = 2026;

-- 4. Eligible-to-consider analytical companies before further metric checks.
-- Decisions 012–013 remove TARIL, Diamond Power and Quality Power from BOTH
-- future quantitative screens; their research and financial rows remain.
SELECT c.company_name
FROM companies AS c
WHERE c.in_analytical_universe
  AND NOT EXISTS (
      SELECT 1 FROM screening_exclusions AS e
      WHERE e.company_id = c.company_id
        AND (e.screen_a_excluded OR e.screen_b_excluded)
  )
ORDER BY c.company_name;

-- 5. Analytical companies with fewer than five financial years.
SELECT c.company_name, COUNT(f.financial_year) AS years_available,
       MIN(f.financial_year) AS first_year,
       MAX(f.financial_year) AS latest_year
FROM companies AS c
LEFT JOIN annual_financials AS f USING (company_id)
WHERE c.in_analytical_universe
GROUP BY c.company_id, c.company_name
HAVING COUNT(f.financial_year) < 5
ORDER BY c.company_name;
