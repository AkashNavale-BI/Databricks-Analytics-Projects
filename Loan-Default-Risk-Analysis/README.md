# Loan Default Risk Analysis: LendingClub

Which loans are most likely to go unpaid, and does the interest cover the losses? An end to end project in Databricks and Power BI.

**Tools:** Databricks (SQL, PySpark, matplotlib), Power BI (data modelling, DAX)

> This is a personal portfolio project on public, anonymised data. It is not client work and is not affiliated with LendingClub.

<img width="3075" height="1763" alt="home" src="https://github.com/user-attachments/assets/e97163e8-0117-4a00-b938-1e6aa5379891" />



## The business problem

A lender earns interest on every loan but loses money when a borrower stops paying. A credit team needs to know which loans carry that risk and whether the interest rate makes up for it. This project treats LendingClub's loans from 2007 to 2018 as the lender's loan book.

The analysis answers six questions:

1. How large is the loan book and how has lending changed by year?
2. What share of finished loans ended in default?
3. How do default and loss differ by grade and by loan term?
4. Which purposes, income levels, debt levels, credit scores and states carry more risk?
5. Does the interest earned in each grade make up for the money lost?
6. Can a simple set of rules separate safer loans from riskier ones?

## Key findings

- 2,260,668 loans worth $34.0bn were issued. Yearly lending grew from $5M in 2007 to $7.9bn in 2018.
- **About 20% of finished loans defaulted**, losing about $2.7bn.
- **Default rate climbs with every grade**, from 6% for A to 50% for G.
- 60 month loans default twice as often as 36 month loans (32% and 16%).
- Small business is the riskiest purpose at 30% and wedding loans the safest at 12%.
- Borrowers with a lower credit score, more debt or less income default more often.
- State matters far less than grade. The 10 biggest states all fall between 18% and 22%.
- **Grades E, F and G lost money** even though they pay the highest interest. A and B returned about 5% and D only broke even.
- **The High risk band holds 22% of loans but 47% of the money lost.**

| Risk band | Loans | Share of loans | Default rate | Share of money lost | Net return | Suggested action |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Low | 1,099,778 | 48.6% | 13% | 22% | 5% | Lend on normal checks |
| Medium | 667,746 | 29.5% | 22% | 31% | 3% | Lend, with a closer look at debt and income |
| High | 493,144 | 21.8% | 34% | 47% | -2% | Add checks or lend smaller amounts |

Default rate, money lost and net return come from finished loans. Loan counts include every loan. Grades E to G and 60 month loans need the same extra care as the High band, and grade D is worth watching.

## Data

[LendingClub loan data](https://www.kaggle.com/datasets/wordsforthewise/lending-club) from Kaggle. The accepted loans file covers 2007 to 2018, with about 2.26 million loans and 151 columns, of which 29 are used. Amounts are in US dollars.

The raw file is not included because it is too large for this repository.

## How it works

Kaggle CSV → Databricks (clean and analyse) → Star schema → Power BI (report)

### 1. Python: load the raw file

Notebook: `01_load_data.py`

- Read the compressed CSV with PySpark
- Kept 29 of the 151 columns and saved them as a raw (bronze) table

### 2. SQL: clean the data

Notebook: `02_clean_data.sql`

- Removed summary lines inside the file, which have no loan amount
- Converted dates, terms and rates stored as text into proper data types
- Treated debt to income values outside 0 to 100 as missing
- Marked every loan as Good, Bad or still Open
- Added money lost, net return and borrower bands for income, debt and credit score

### 3. SQL: analyse

Notebook: `03_analysis.sql`

- Default and loss by grade, term and purpose
- Default rate by income, debt to income, credit score and state
- CTEs and window functions for share of loss, yearly growth and the riskiest purposes in each grade

### 4. Python: build the risk band

Notebook: `04_explore_risk_bands.py`

- Checked blanks and summaries with PySpark and plotted charts with matplotlib
- Gave each loan one point for each warning sign known before lending

| Warning sign | Rule |
| --- | --- |
| Weaker credit score | FICO below 690 |
| More existing debt | Debt to income above 20 |
| Longer loan | 60 month term |
| Large loan for the income | Loan amount above 25% of yearly income |
| Frequent credit enquiries | 2 or more in the last 6 months |

3 points or more is High, 2 is Medium and 0 or 1 is Low. The band still separates risk inside each grade. In grade C, High band loans default at 29% against 18% for Low.

### 5. SQL: star schema

Notebook: `05_star_schema.sql`

- One fact table with a row for every loan
- Dimension tables for grade, purpose, state and risk band
- Checks for repeated keys and loans without a match

### 6. Power BI: model and report

Report: `loan_risk_dashboard.pbix`

- Imported the tables from Databricks and added a date table
- 20 DAX measures for lending, default, loss, return and yearly change, listed in [dax_measures.md](dax_measures.md)
- Four pages with page navigation, synced slicers and a clear all button
- Checked totals against SQL before building the pages

## Dashboard

| Page | What it shows |
| --- | --- |
| Home | Navigation to the report pages and a short glossary |
| Portfolio Overview | Loans, money lent, average loan, interest and default rate, with lending by year, purpose, outcome and state |
| Default Drivers | Default and loss by grade, term, purpose, credit score, debt to income and income |
| Risk vs Return | Net return by grade and a comparison of the risk bands |

<img width="3075" height="1763" alt="portfolio overview" src="https://github.com/user-attachments/assets/de53c5db-b645-4f6c-9d75-ef6515e52d63" />



<img width="3075" height="1763" alt="default drivers" src="https://github.com/user-attachments/assets/9692de11-1ae2-43c5-b4ca-cd8cc1c7b1a5" />



<img width="3075" height="1763" alt="risk vs return" src="https://github.com/user-attachments/assets/3c6d57c6-43a3-492e-87e3-9b8dfc301f7a" />



## Code highlights

Finding the three riskiest purposes inside each grade in SQL:

```sql
WITH purpose_by_grade AS (
  SELECT grade, purpose, COUNT(*) AS closed_loans,
         ROUND(AVG(is_default) * 100, 2) AS default_rate_pct
  FROM workspace.loan_risk.silver_loans
  WHERE is_closed = 1
  GROUP BY grade, purpose
  HAVING COUNT(*) >= 500
),
ranked AS (
  SELECT *,
         RANK() OVER (PARTITION BY grade ORDER BY default_rate_pct DESC) AS risk_rank
  FROM purpose_by_grade
)
SELECT grade, risk_rank, purpose, closed_loans, default_rate_pct
FROM ranked
WHERE risk_rank <= 3
ORDER BY grade, risk_rank;
```

Scoring every loan in PySpark:

```python
loan_to_income = F.when(F.col("annual_inc") > 0, F.col("loan_amnt") / F.col("annual_inc"))

scored = loans.withColumn(
    "risk_score",
      F.when(F.col("fico_score") < 690, 1).otherwise(0)       # weaker credit score
    + F.when(F.col("dti") > 20, 1).otherwise(0)               # already carries more debt
    + F.when(F.col("term_months") == 60, 1).otherwise(0)      # longer loan
    + F.when(loan_to_income > 0.25, 1).otherwise(0)           # large loan for the income
    + F.when(F.col("inq_last_6mths") >= 2, 1).otherwise(0)    # asked for credit often lately
)
```

## Repository structure

```
Loan-Default-Risk-Analysis/
├── README.md
├── databricks_notebooks/
│   ├── 01_load_data.py
│   ├── 02_clean_data.sql
│   ├── 03_analysis.sql
│   ├── 04_explore_risk_bands.py
│   └── 05_star_schema.sql
├── BRD.pdf
├── dax_measures.md
└── loan_risk_dashboard.pdf
```

The Power BI file is too large for a normal upload, so it is on the [Releases page](https://github.com/AkashNavale-BI/Databricks-Analytics-Projects/releases).

## Run it yourself

To only view the report, open `loan_risk_dashboard.pdf`. To rebuild it from the raw data:

1. Download `accepted_2007_to_2018Q4.csv.gz` from Kaggle.
2. In Databricks (the free edition works), run the first cell of `01_load_data`, upload the file to the `workspace.loan_risk.raw` volume, then run the rest.
3. Run notebooks `02` to `05` in order.
4. Download the `.pbix` from Releases, point its queries to your own Databricks server hostname and HTTP path, sign in and select **Refresh**.

## Limitations

- Default rate, money lost and net return use finished loans only. Many loans from 2016 to 2018 were still running, so those years are early figures.
- Net return covers the whole life of a loan. It is not a yearly rate.
- The risk band is a points rule, not a prediction model, and it has not been tested on newer loans.
- Only approved loans are included. Rejected applications are left out.

## Author

Akash Navale, Data Analyst · [GitHub](https://github.com/AkashNavale-BI)
