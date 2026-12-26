# Databricks notebook source
# MAGIC %md
# MAGIC **Step 4 - explore and build risk bands in Python**

# COMMAND ----------

# MAGIC %md
# MAGIC **Cells 1 to 3 load the table and check the numbers and blanks.**

# COMMAND ----------

# load the clean table
from pyspark.sql import functions as F
import matplotlib.pyplot as plt
loans = spark.table("workspace.loan_risk.silver_loans")
closed = loans.filter(F.col("is_closed") == 1) # only finished loans show who defaulted
print("All loans:", loans.count())
print("Closed loans:", closed.count())


# COMMAND ----------

# quick summary of the main number columns
display(loans.select("loan_amnt", "int_rate", "annual_inc", "dti", "fico_score")
 .summary("count", "mean", "min", "50%", "max"))


# COMMAND ----------

# how many blanks does each column have?
blanks = loans.select([F.sum(F.col(c).isNull().cast("int")).alias(c) for c in
loans.columns])
display(blanks)


# COMMAND ----------

# MAGIC %md
# MAGIC **Cells 4 and 5 draw simple charts.**

# COMMAND ----------

# a small helper, so we don't repeat the same chart code
def default_rate_chart(column, title):
 data = (closed.groupBy(column)
 .agg((F.avg("is_default") * 100).alias("default_rate"))
 .orderBy(column)
 .toPandas()) # only a few rows, so it is safe to bring into Python
 plt.figure(figsize=(8, 4))
 plt.bar(data[column].astype(str), data["default_rate"])
 plt.title(title)
 plt.ylabel("Default rate %")
 plt.show()
default_rate_chart("grade", "Default rate by grade")
default_rate_chart("term_months", "Default rate by loan term (months)")

# COMMAND ----------

# how big are most loans?
amounts = loans.select("loan_amnt").sample(0.05, seed=42).toPandas() # 5% is enough to see the shape
plt.figure(figsize=(8, 4))
plt.hist(amounts["loan_amnt"], bins=30)
plt.title("Loan amounts")
plt.xlabel("Loan amount")
plt.ylabel("Number of loans (5% sample)")
plt.show()

# COMMAND ----------

# MAGIC %md
# MAGIC **Cell 6 gives each loan one point for each warning sign known before lending. 0 or 1 points is
# MAGIC Low, 2 is Medium and 3 or more is High.**

# COMMAND ----------

# risk score - one point for each warning sign we know BEFORE lending
loan_to_income = F.when(F.col("annual_inc") > 0, F.col("loan_amnt") / F.col("annual_inc"))
scored = loans.withColumn(
 "risk_score",
 F.when(F.col("fico_score") < 690, 1).otherwise(0) # weaker credit score
 + F.when(F.col("dti") > 20, 1).otherwise(0) # already carries more debt
 + F.when(F.col("term_months") == 60, 1).otherwise(0) # longer loan
 + F.when(loan_to_income > 0.25, 1).otherwise(0) # large loan for the income
 + F.when(F.col("inq_last_6mths") >= 2, 1).otherwise(0) # asked for credit often lately
)
scored = scored.withColumn(
 "risk_band",
 F.when(F.col("risk_score") >= 3, "High")
 .when(F.col("risk_score") == 2, "Medium")
 .otherwise("Low")
)
(scored.write
 .mode("overwrite")
 .option("overwriteSchema", True)
 .saveAsTable("workspace.loan_risk.silver_loans_scored"))

# COMMAND ----------

# MAGIC %md
# MAGIC **Cell 7: test the bands. Default rate should rise from Low to Medium to High**

# COMMAND ----------

# test the bands. Default rate should rise from Low to Medium to High 

scored_closed = (spark.table("workspace.loan_risk.silver_loans_scored")
 .filter(F.col("is_closed") == 1))
display(scored_closed.groupBy("risk_band")
 .agg(F.count("*").alias("closed_loans"),
 F.round(F.avg("is_default") * 100, 2).alias("default_rate_pct"))
 .orderBy("default_rate_pct"))


# COMMAND ----------

# does the risk band add anything on top of the grade?
display(scored_closed.groupBy("grade")
 .pivot("risk_band", ["Low", "Medium", "High"])
 .agg(F.round(F.avg("is_default") * 100, 2))
 .orderBy("grade"))
