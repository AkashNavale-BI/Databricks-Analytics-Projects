# Databricks notebook source
# MAGIC %md
# MAGIC **Step 2 - Check and clean the data in SQL**

# COMMAND ----------

# MAGIC %sql
# MAGIC -- how many rows are real loans?
# MAGIC -- try_cast gives an empty value (not an error) when the text is not a number
# MAGIC SELECT
# MAGIC  COUNT(*) AS all_rows,
# MAGIC  COUNT(try_cast(loan_amnt AS DOUBLE)) AS real_loans,
# MAGIC  COUNT(*) - COUNT(try_cast(loan_amnt AS DOUBLE)) AS junk_rows
# MAGIC FROM workspace.loan_risk.bronze_loans;
# MAGIC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- which loan statuses exist?
# MAGIC SELECT loan_status, COUNT(*) AS loans
# MAGIC FROM workspace.loan_risk.bronze_loans
# MAGIC GROUP BY loan_status
# MAGIC ORDER BY loans DESC;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- is any loan repeated? (a good result is no rows)
# MAGIC SELECT id, COUNT(*) AS times_seen
# MAGIC FROM workspace.loan_risk.bronze_loans
# MAGIC WHERE try_cast(loan_amnt AS DOUBLE) IS NOT NULL
# MAGIC GROUP BY id
# MAGIC HAVING COUNT(*) > 1;
# MAGIC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- see how the values are written before cleaning them
# MAGIC SELECT issue_d, term, int_rate, emp_length, revol_util, delinq_2yrs, dti
# MAGIC FROM workspace.loan_risk.bronze_loans
# MAGIC LIMIT 20;
# MAGIC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- build the clean table ("silver")
# MAGIC -- it does the cleaning in three steps: fix the data types, label each loan, then add the money columns and bands.
# MAGIC
# MAGIC CREATE OR REPLACE TABLE workspace.loan_risk.silver_loans AS
# MAGIC WITH typed AS (
# MAGIC  -- Step 1: give every column the right data type
# MAGIC  SELECT
# MAGIC  id AS loan_id,
# MAGIC  to_date(issue_d, 'MMM-yyyy') AS issue_date, -- Dec-2015 becomes 2015-12-01 
# MAGIC
# MAGIC try_cast(loan_amnt AS DOUBLE) AS loan_amnt,
# MAGIC  try_cast(funded_amnt AS DOUBLE) AS funded_amnt,
# MAGIC  try_cast(regexp_extract(term, '[0-9]+', 0) AS INT) AS term_months,
# MAGIC -- " 36 months" becomes 36
# MAGIC  try_cast(replace(int_rate, '%', '') AS DOUBLE) / 100 AS int_rate, -- 13.99 becomes 0.1399
# MAGIC  try_cast(installment AS DOUBLE) AS installment,
# MAGIC  grade,
# MAGIC  sub_grade,
# MAGIC  purpose,
# MAGIC  application_type,
# MAGIC  CASE
# MAGIC  WHEN emp_length = '< 1 year' THEN 0
# MAGIC  WHEN emp_length = '10+ years' THEN 10
# MAGIC  ELSE try_cast(regexp_extract(emp_length, '[0-9]+', 0) AS INT)
# MAGIC  END AS
# MAGIC emp_length_years,
# MAGIC  CASE WHEN home_ownership IN ('ANY', 'NONE') THEN 'OTHER'
# MAGIC  ELSE home_ownership END AS
# MAGIC home_ownership,
# MAGIC  try_cast(annual_inc AS DOUBLE) AS annual_inc,
# MAGIC  verification_status,
# MAGIC  addr_state,
# MAGIC  CASE WHEN try_cast(dti AS DOUBLE) BETWEEN 0 AND 100 -- values outside 0 to 100 are treated as missing
# MAGIC  THEN try_cast(dti AS DOUBLE) END AS dti,
# MAGIC  try_cast(try_cast(delinq_2yrs AS DOUBLE) AS INT) AS delinq_2yrs, -- "1.0" becomes 1
# MAGIC  (try_cast(fico_range_low AS DOUBLE) + try_cast(fico_range_high AS
# MAGIC DOUBLE)) / 2 AS fico_score,
# MAGIC  try_cast(try_cast(inq_last_6mths AS DOUBLE) AS INT) AS
# MAGIC inq_last_6mths,
# MAGIC  try_cast(replace(revol_util, '%', '') AS DOUBLE) / 100 AS revol_util,
# MAGIC  loan_status,
# MAGIC  try_cast(total_pymnt AS DOUBLE) AS total_pymnt,
# MAGIC  try_cast(total_rec_prncp AS DOUBLE) AS
# MAGIC total_rec_prncp,
# MAGIC  try_cast(total_rec_int AS DOUBLE) AS total_rec_int,
# MAGIC  try_cast(total_rec_late_fee AS DOUBLE) AS
# MAGIC total_rec_late_fee,
# MAGIC  try_cast(recoveries AS DOUBLE) AS recoveries,
# MAGIC  try_cast(collection_recovery_fee AS DOUBLE) AS
# MAGIC collection_recovery_fee 
# MAGIC FROM workspace.loan_risk.bronze_loans
# MAGIC  WHERE try_cast(loan_amnt AS DOUBLE) IS NOT NULL -- leave out the junk rows
# MAGIC ),
# MAGIC labelled AS (
# MAGIC  -- Step 2: mark every loan as Good, Bad or still Open
# MAGIC  SELECT *,
# MAGIC  CASE
# MAGIC   WHEN loan_status LIKE '%Fully Paid' THEN 'Good'
# MAGIC   WHEN loan_status LIKE '%Charged Off' OR loan_status = 'Default' THEN 'Bad'
# MAGIC   ELSE 'Open'
# MAGIC END AS loan_outcome
# MAGIC  FROM typed
# MAGIC )
# MAGIC
# MAGIC -- Step 3: add the flags, the money columns and the bands
# MAGIC SELECT *,
# MAGIC  CASE WHEN loan_outcome IN ('Good', 'Bad') THEN 1 ELSE 0 END AS is_closed,
# MAGIC  CASE WHEN loan_outcome = 'Bad' THEN 1 ELSE 0 END AS is_default,
# MAGIC  -- money lost = amount lent - principal paid back - money recovered + cost of recovering it
# MAGIC  CASE WHEN loan_outcome = 'Bad'
# MAGIC  THEN greatest(funded_amnt - total_rec_prncp - recoveries +
# MAGIC collection_recovery_fee, 0)
# MAGIC  ELSE 0 END AS net_loss,
# MAGIC  -- gain or loss on a finished loan = everything paid back - recovery cost - amount lent
# MAGIC  CASE WHEN loan_outcome IN ('Good', 'Bad')
# MAGIC  THEN total_pymnt - collection_recovery_fee - funded_amnt END AS
# MAGIC net_return,
# MAGIC  -- bands group similar borrowers; the _order columns keep the bands in order in charts
# MAGIC  CASE WHEN annual_inc IS NULL THEN 'Unknown'
# MAGIC  WHEN annual_inc < 40000 THEN 'Under 40K'
# MAGIC  WHEN annual_inc < 70000 THEN '40K to 70K'
# MAGIC  WHEN annual_inc < 100000 THEN '70K to 100K'
# MAGIC  ELSE '100K and above' END AS income_band,
# MAGIC  CASE WHEN annual_inc IS NULL THEN 5
# MAGIC  WHEN annual_inc < 40000 THEN 1
# MAGIC  WHEN annual_inc < 70000 THEN 2
# MAGIC  WHEN annual_inc < 100000 THEN 3
# MAGIC  ELSE 4 END AS
# MAGIC income_band_order,
# MAGIC  CASE WHEN dti IS NULL THEN 'Unknown'
# MAGIC  WHEN dti < 10 THEN 'Under 10'
# MAGIC  WHEN dti < 20 THEN '10 to 20'
# MAGIC  WHEN dti < 30 THEN '20 to 30'
# MAGIC  ELSE '30 and above' END AS dti_band,
# MAGIC  CASE WHEN dti IS NULL THEN 5
# MAGIC  WHEN dti < 10 THEN 1
# MAGIC  WHEN dti < 20 THEN 2
# MAGIC  WHEN dti < 30 THEN 3
# MAGIC  ELSE 4 END AS
# MAGIC dti_band_order,
# MAGIC  CASE WHEN fico_score IS NULL THEN 'Unknown'
# MAGIC  WHEN fico_score < 680 THEN 'Below 680'
# MAGIC  WHEN fico_score < 720 THEN '680 to 719'
# MAGIC  WHEN fico_score < 760 THEN '720 to 759'
# MAGIC  ELSE '760 and above' END AS fico_band,
# MAGIC  CASE WHEN fico_score IS NULL THEN 5
# MAGIC  WHEN fico_score < 680 THEN 1
# MAGIC  WHEN fico_score < 720 THEN 2
# MAGIC  WHEN fico_score < 760 THEN 3
# MAGIC  ELSE 4 END AS
# MAGIC fico_band_order
# MAGIC FROM labelled;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- check there is one clean row for every real loan (compare with cell 1)
# MAGIC SELECT COUNT(*) AS silver_rows
# MAGIC FROM workspace.loan_risk.silver_loans;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- check every status got the right result
# MAGIC SELECT loan_status, loan_outcome, COUNT(*) AS loans
# MAGIC FROM workspace.loan_risk.silver_loans
# MAGIC GROUP BY loan_status, loan_outcome
# MAGIC ORDER BY loans DESC;
# MAGIC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- check how many values are missing
# MAGIC SELECT
# MAGIC  COUNT(*) - COUNT(issue_date) AS missing_issue_date,
# MAGIC  COUNT(*) - COUNT(term_months) AS missing_term,
# MAGIC  COUNT(*) - COUNT(int_rate) AS missing_int_rate,
# MAGIC  COUNT(*) - COUNT(annual_inc) AS missing_income,
# MAGIC  COUNT(*) - COUNT(dti) AS missing_dti,
# MAGIC  COUNT(*) - COUNT(fico_score) AS missing_fico,
# MAGIC  COUNT(*) - COUNT(emp_length_years) AS missing_emp_length
# MAGIC FROM workspace.loan_risk.silver_loans;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- check total_pymnt = principal + interest + late fees + recoveries
# MAGIC SELECT
# MAGIC  COUNT(*) AS loans_checked,
# MAGIC  SUM(CASE WHEN abs(total_pymnt - (total_rec_prncp + total_rec_int +
# MAGIC total_rec_late_fee + recoveries)) > 1
# MAGIC  THEN 1 ELSE 0 END) AS loans_that_do_not_match
# MAGIC FROM workspace.loan_risk.silver_loans;
# MAGIC