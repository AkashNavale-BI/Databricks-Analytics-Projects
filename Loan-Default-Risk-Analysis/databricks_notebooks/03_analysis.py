# Databricks notebook source
# MAGIC %md
# MAGIC **Step 3 - Analysis in SQL**
# MAGIC  - Here each cell answers one business question from the BRD

# COMMAND ----------

# MAGIC %md
# MAGIC **how big is the loan book?**
# MAGIC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- how big is the loan book?
# MAGIC -- i.e. the whole loan book in one row
# MAGIC -- CAST(... AS BIGINT) shows big money totals as plain whole numbers
# MAGIC SELECT
# MAGIC  COUNT(*) AS total_loans,
# MAGIC  CAST(SUM(funded_amnt) AS BIGINT) AS funded_amount,
# MAGIC  ROUND(AVG(loan_amnt)) AS avg_loan_amount,
# MAGIC  ROUND(AVG(int_rate) * 100, 2) AS avg_interest_pct,
# MAGIC  SUM(is_closed) AS closed_loans,
# MAGIC  ROUND(SUM(is_default) * 100.0 / SUM(is_closed), 2) AS default_rate_pct,
# MAGIC  CAST(SUM(net_loss) AS BIGINT) AS net_loss
# MAGIC FROM workspace.loan_risk.silver_loans;
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC **Does the interest rate make up for the risk? A net_return_pct below 0 means that
# MAGIC grade lost money on its finished loans.**
# MAGIC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- by grade - does the interest rate make up for the risk?
# MAGIC -- is_default is 0 or 1, so its average is the share of loans that defaulted
# MAGIC SELECT
# MAGIC  grade,
# MAGIC  COUNT(*) AS closed_loans,
# MAGIC  ROUND(AVG(int_rate) * 100, 2) AS avg_interest_pct,
# MAGIC  ROUND(AVG(is_default) * 100, 2) AS default_rate_pct,
# MAGIC  ROUND(SUM(net_loss) * 100 / SUM(funded_amnt), 2) AS loss_rate_pct,
# MAGIC  ROUND(SUM(net_return) * 100 / SUM(funded_amnt), 2) AS net_return_pct
# MAGIC FROM workspace.loan_risk.silver_loans
# MAGIC WHERE is_closed = 1
# MAGIC GROUP BY grade
# MAGIC ORDER BY grade;
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC **Cells 3 and 4: are longer loans riskier, and which purposes are riskiest?**
# MAGIC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- by loan term (36 or 60 months)
# MAGIC SELECT
# MAGIC  term_months,
# MAGIC  COUNT(*) AS closed_loans,
# MAGIC  ROUND(AVG(int_rate) * 100, 2) AS avg_interest_pct,
# MAGIC  ROUND(AVG(is_default) * 100, 2) AS default_rate_pct,
# MAGIC  ROUND(SUM(net_loss) * 100 / SUM(funded_amnt), 2) AS loss_rate_pct
# MAGIC FROM workspace.loan_risk.silver_loans
# MAGIC WHERE is_closed = 1
# MAGIC GROUP BY term_months
# MAGIC ORDER BY term_months;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- by purpose of the loan
# MAGIC SELECT
# MAGIC  purpose,
# MAGIC  COUNT(*) AS closed_loans,
# MAGIC  ROUND(AVG(is_default) * 100, 2) AS default_rate_pct,
# MAGIC  CAST(SUM(net_loss) AS BIGINT) AS net_loss
# MAGIC FROM workspace.loan_risk.silver_loans
# MAGIC WHERE is_closed = 1
# MAGIC GROUP BY purpose
# MAGIC HAVING COUNT(*) >= 1000 -- very small groups give misleading rates
# MAGIC ORDER BY default_rate_pct DESC;

# COMMAND ----------

# MAGIC %md
# MAGIC **Cells 5 to 8: how do income, debt, credit score and state change the risk?**

# COMMAND ----------

# MAGIC %sql
# MAGIC -- by income band
# MAGIC SELECT income_band, COUNT(*) AS closed_loans,
# MAGIC  ROUND(AVG(is_default) * 100, 2) AS default_rate_pct
# MAGIC FROM workspace.loan_risk.silver_loans
# MAGIC WHERE is_closed = 1
# MAGIC GROUP BY income_band, income_band_order
# MAGIC ORDER BY income_band_order;
# MAGIC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- by debt-to-income band
# MAGIC SELECT dti_band, COUNT(*) AS closed_loans,
# MAGIC  ROUND(AVG(is_default) * 100, 2) AS default_rate_pct
# MAGIC FROM workspace.loan_risk.silver_loans
# MAGIC WHERE is_closed = 1
# MAGIC GROUP BY dti_band, dti_band_order
# MAGIC ORDER BY dti_band_order;
# MAGIC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- by credit score (FICO) band
# MAGIC SELECT fico_band, COUNT(*) AS closed_loans,
# MAGIC  ROUND(AVG(is_default) * 100, 2) AS default_rate_pct
# MAGIC FROM workspace.loan_risk.silver_loans
# MAGIC WHERE is_closed = 1
# MAGIC GROUP BY fico_band, fico_band_order
# MAGIC ORDER BY fico_band_order;
# MAGIC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- 10 states with the highest default rate
# MAGIC SELECT addr_state, COUNT(*) AS closed_loans,
# MAGIC  ROUND(AVG(is_default) * 100, 2) AS default_rate_pct
# MAGIC FROM workspace.loan_risk.silver_loans
# MAGIC WHERE is_closed = 1
# MAGIC GROUP BY addr_state
# MAGIC HAVING COUNT(*) >= 1000
# MAGIC ORDER BY default_rate_pct DESC
# MAGIC LIMIT 10;

# COMMAND ----------

# MAGIC %md
# MAGIC **Cell 9: how did each year’s loans perform? Recent loans have not had time to finish, so
# MAGIC compare years only where closed_pct is high.**

# COMMAND ----------

# MAGIC %sql
# MAGIC -- by year the loan was given (read default rate together with closed_pct)
# MAGIC -- here NULLIF stops a "divide by zero" error when a year has no closed loans
# MAGIC SELECT
# MAGIC  year(issue_date) AS issue_year,
# MAGIC  term_months,
# MAGIC  COUNT(*) AS loans_given,
# MAGIC  ROUND(AVG(is_closed) * 100, 1) AS closed_pct,
# MAGIC  ROUND(SUM(is_default) * 100.0 / NULLIF(SUM(is_closed), 0), 2) AS default_rate_pct
# MAGIC FROM workspace.loan_risk.silver_loans
# MAGIC GROUP BY year(issue_date), term_months
# MAGIC ORDER BY issue_year, term_months;
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC **Each grade's share of all money lost**

# COMMAND ----------

# MAGIC %sql
# MAGIC -- each grade's share of all money lost (window function)
# MAGIC SELECT
# MAGIC  grade,
# MAGIC  CAST(SUM(net_loss) AS BIGINT) AS net_loss,
# MAGIC  ROUND(SUM(net_loss) * 100 / SUM(SUM(net_loss)) OVER (), 1) AS share_of_total_loss_pct
# MAGIC FROM workspace.loan_risk.silver_loans
# MAGIC GROUP BY grade
# MAGIC ORDER BY grade;

# COMMAND ----------

# MAGIC %md
# MAGIC **3 riskiest purposes inside each grade**

# COMMAND ----------

# MAGIC %sql
# MAGIC -- the 3 riskiest purposes inside each grade (CTE + RANK)
# MAGIC WITH purpose_by_grade AS (
# MAGIC  SELECT grade, purpose, COUNT(*) AS closed_loans,
# MAGIC  ROUND(AVG(is_default) * 100, 2) AS default_rate_pct
# MAGIC  FROM workspace.loan_risk.silver_loans
# MAGIC  WHERE is_closed = 1
# MAGIC  GROUP BY grade, purpose
# MAGIC  HAVING COUNT(*) >= 500
# MAGIC ),
# MAGIC ranked AS (
# MAGIC  SELECT *,
# MAGIC  RANK() OVER (PARTITION BY grade ORDER BY default_rate_pct DESC) AS risk_rank
# MAGIC  FROM purpose_by_grade
# MAGIC )
# MAGIC SELECT grade, risk_rank, purpose, closed_loans, default_rate_pct
# MAGIC FROM ranked
# MAGIC WHERE risk_rank <= 3
# MAGIC ORDER BY grade, risk_rank;

# COMMAND ----------

# MAGIC %md
# MAGIC **Lending by year with a running total and growth**

# COMMAND ----------

# MAGIC %sql
# MAGIC -- lending by year, with a running total and growth (window functions)
# MAGIC WITH yearly AS (
# MAGIC  SELECT year(issue_date) AS issue_year, SUM(funded_amnt) AS funded
# MAGIC  FROM workspace.loan_risk.silver_loans
# MAGIC  GROUP BY year(issue_date)
# MAGIC )
# MAGIC SELECT
# MAGIC  issue_year,
# MAGIC  CAST(funded AS BIGINT) AS funded_amount,
# MAGIC  CAST(SUM(funded) OVER (ORDER BY issue_year) AS BIGINT) AS running_total,
# MAGIC  ROUND((funded - LAG(funded) OVER (ORDER BY issue_year)) * 100
# MAGIC  / LAG(funded) OVER (ORDER BY issue_year), 1) AS growth_pct
# MAGIC FROM yearly
# MAGIC ORDER BY issue_year;