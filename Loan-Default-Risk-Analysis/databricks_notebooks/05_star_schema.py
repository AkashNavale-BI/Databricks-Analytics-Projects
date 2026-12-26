# Databricks notebook source
# MAGIC %md
# MAGIC **Step 5 - build the star schema in SQL**

# COMMAND ----------

# MAGIC %md
# MAGIC **Building the fact table**

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Fact table - one row for every loan
# MAGIC CREATE OR REPLACE TABLE workspace.loan_risk.fact_loans AS
# MAGIC SELECT
# MAGIC  loan_id, issue_date, sub_grade, purpose, addr_state, risk_band, risk_score,
# MAGIC  term_months, application_type, home_ownership, verification_status, emp_length_years,
# MAGIC  loan_amnt, funded_amnt, int_rate, installment, annual_inc, dti, fico_score,
# MAGIC  income_band, income_band_order, dti_band, dti_band_order, fico_band, fico_band_order,
# MAGIC  loan_status, loan_outcome, is_closed, is_default, net_loss, net_return
# MAGIC FROM workspace.loan_risk.silver_loans_scored;
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC **Building the four dimensions.**

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Grade dimension
# MAGIC CREATE OR REPLACE TABLE workspace.loan_risk.dim_grade AS
# MAGIC SELECT DISTINCT sub_grade, grade
# MAGIC FROM workspace.loan_risk.silver_loans_scored
# MAGIC WHERE sub_grade IS NOT NULL;
# MAGIC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- purpose dimension
# MAGIC CREATE OR REPLACE TABLE workspace.loan_risk.dim_purpose AS
# MAGIC SELECT DISTINCT
# MAGIC  purpose,
# MAGIC  initcap(replace(purpose, '_', ' ')) AS purpose_name --debt_consolidation becomes Debt Consolidation
# MAGIC FROM workspace.loan_risk.silver_loans_scored
# MAGIC WHERE purpose IS NOT NULL;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- state dimension, with US Census regions
# MAGIC CREATE OR REPLACE TABLE workspace.loan_risk.dim_state AS
# MAGIC SELECT DISTINCT
# MAGIC  addr_state AS state_code,
# MAGIC  CASE
# MAGIC  WHEN addr_state IN ('CT','ME','MA','NH','RI','VT','NJ','NY','PA') THEN
# MAGIC 'Northeast'
# MAGIC  WHEN addr_state IN
# MAGIC ('IL','IN','MI','OH','WI','IA','KS','MN','MO','NE','ND','SD') THEN 'Midwest'
# MAGIC  WHEN addr_state IN
# MAGIC ('DE','FL','GA','MD','NC','SC','VA','DC','WV','AL','KY','MS','TN','AR','LA','
# MAGIC OK','TX') THEN 'South'
# MAGIC  WHEN addr_state IN
# MAGIC ('AZ','CO','ID','MT','NV','NM','UT','WY','AK','CA','HI','OR','WA') THEN
# MAGIC 'West'
# MAGIC  ELSE 'Other'
# MAGIC  END AS region
# MAGIC FROM workspace.loan_risk.silver_loans_scored
# MAGIC WHERE addr_state IS NOT NULL;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- risk band dimension
# MAGIC CREATE OR REPLACE TABLE workspace.loan_risk.dim_risk_band AS
# MAGIC SELECT * FROM VALUES ('Low', 1), ('Medium', 2), ('High', 3) AS t(risk_band, band_order);

# COMMAND ----------

# MAGIC %md
# MAGIC **Check the model. In cell 6 the two numbers must be equal on every line, and in
# MAGIC cell 7 every number must be 0.**

# COMMAND ----------

# MAGIC %sql
# MAGIC -- check each dimension has no repeated key (the two numbers must be equal)
# MAGIC SELECT 'dim_grade' AS table_name, COUNT(*) AS row_count, COUNT(DISTINCT
# MAGIC sub_grade) AS unique_keys
# MAGIC FROM workspace.loan_risk.dim_grade
# MAGIC UNION ALL
# MAGIC SELECT 'dim_purpose', COUNT(*), COUNT(DISTINCT purpose) FROM
# MAGIC workspace.loan_risk.dim_purpose
# MAGIC UNION ALL
# MAGIC SELECT 'dim_state', COUNT(*), COUNT(DISTINCT state_code) FROM
# MAGIC workspace.loan_risk.dim_state
# MAGIC UNION ALL
# MAGIC SELECT 'dim_risk_band', COUNT(*), COUNT(DISTINCT risk_band) FROM
# MAGIC workspace.loan_risk.dim_risk_band;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- check every loan finds a match in every dimension (all should be 0)
# MAGIC SELECT
# MAGIC  SUM(CASE WHEN g.sub_grade IS NULL THEN 1 ELSE 0 END) AS no_grade,
# MAGIC  SUM(CASE WHEN p.purpose IS NULL THEN 1 ELSE 0 END) AS no_purpose,
# MAGIC  SUM(CASE WHEN s.state_code IS NULL THEN 1 ELSE 0 END) AS no_state,
# MAGIC  SUM(CASE WHEN r.risk_band IS NULL THEN 1 ELSE 0 END) AS no_risk_band
# MAGIC FROM workspace.loan_risk.fact_loans AS f
# MAGIC LEFT JOIN workspace.loan_risk.dim_grade AS g ON f.sub_grade = g.sub_grade
# MAGIC LEFT JOIN workspace.loan_risk.dim_purpose AS p ON f.purpose = p.purpose
# MAGIC LEFT JOIN workspace.loan_risk.dim_state AS s ON f.addr_state = s.state_code
# MAGIC LEFT JOIN workspace.loan_risk.dim_risk_band AS r ON f.risk_band = r.risk_band;

# COMMAND ----------

# MAGIC %md
# MAGIC **Here cells 8 and 9 give the numbers that Power BI must match in Step 9. So better to keep a screenshot of
# MAGIC both results.**
# MAGIC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- better to keep this result - Power BI must show the same numbers by grade
# MAGIC SELECT
# MAGIC  g.grade,
# MAGIC  COUNT(*) AS total_loans,
# MAGIC  CAST(SUM(f.funded_amnt) AS BIGINT) AS funded_amount,
# MAGIC  SUM(f.is_closed) AS closed_loans,
# MAGIC  SUM(f.is_default) AS defaulted_loans,
# MAGIC  ROUND(SUM(f.is_default) * 100.0 / SUM(f.is_closed), 2) AS default_rate_pct,
# MAGIC  CAST(SUM(f.net_loss) AS BIGINT) AS net_loss
# MAGIC FROM workspace.loan_risk.fact_loans AS f
# MAGIC JOIN workspace.loan_risk.dim_grade AS g ON f.sub_grade = g.sub_grade
# MAGIC GROUP BY g.grade
# MAGIC ORDER BY g.grade;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- a second check for Power BI - i.e. loans given in 2015 only
# MAGIC SELECT
# MAGIC  COUNT(*) AS total_loans,
# MAGIC  SUM(is_default) AS defaulted_loans,
# MAGIC  ROUND(SUM(is_default) * 100.0 / SUM(is_closed), 2) AS default_rate_pct
# MAGIC FROM workspace.loan_risk.fact_loans
# MAGIC WHERE year(issue_date) = 2015;