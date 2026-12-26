# Databricks notebook source
# MAGIC %md
# MAGIC **Step 1 - Load the raw data in Python**

# COMMAND ----------

# create a schema (a folder for our tables) and a volume (a folder for files)
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.loan_risk")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.loan_risk.raw")


# COMMAND ----------

# read the CSV file
file_path = "/Volumes/workspace/loan_risk/raw/accepted_2007_to_2018Q4.csv"
raw = (spark.read
 .option("header", True) # the first line holds the column names
 .option("multiLine", True) # some text values contain line breaks
 .option("escape", '"') # some text values contain quote marks
 .csv(file_path))
print("Columns in the file:", len(raw.columns))

# COMMAND ----------

# keep only the columns we need
columns_needed = [
 # about the loan
 "id", "issue_d", "loan_amnt", "funded_amnt", "term", "int_rate",
"installment",
 "grade", "sub_grade", "purpose", "application_type",
 # about the borrower
 "emp_length", "home_ownership", "annual_inc", "verification_status",
"addr_state",
 "dti", "delinq_2yrs", "fico_range_low", "fico_range_high",
"inq_last_6mths", "revol_util",
 # what happened after the money was lent
 "loan_status", "total_pymnt", "total_rec_prncp", "total_rec_int",
"total_rec_late_fee",
 "recoveries", "collection_recovery_fee",
]
bronze = raw.select(columns_needed)
print("Columns kept:", len(bronze.columns))

# COMMAND ----------

# save it as a table. "Bronze" means raw data, exactly as it arrived
(bronze.write
 .mode("overwrite")
 .option("overwriteSchema", True)
 .saveAsTable("workspace.loan_risk.bronze_loans"))
saved = spark.table("workspace.loan_risk.bronze_loans")
print("Rows saved:", saved.count())
display(saved.limit(10))