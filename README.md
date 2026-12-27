# Databricks Analytics Projects

A hands-on portfolio of projects built with Databricks and related analytics tools. It covers the work from raw data to finished report: loading, cleaning, SQL analysis, Python exploration, data modelling and business intelligence.

Each project lives in its own folder with its own documentation, code and supporting files.

## What You'll Find Here

Depending on the project, you may find examples of:

- **Data engineering:** loading raw files into Databricks and saving them as bronze and silver tables.
- **Data cleaning and transformation:** SQL and PySpark to fix data types, handle missing or odd values and add new columns.
- **Analysis:** SQL with CTEs and window functions, and charts in Python using matplotlib.
- **Data modelling:** star schemas with fact and dimension tables.
- **Business intelligence:** Power BI reports, interactive dashboards, DAX measures and KPI analysis.
- **Data quality and validation:** checks on data types, repeated keys, unmatched records and totals.

Not every project uses every technology. Each project's README describes its actual approach and tools.

## Project Index

| Project | Question it answers | Tools |
| --- | --- | --- |
| [Loan Default Risk Analysis](Loan-Default-Risk-Analysis) | Which loans are most likely to go unpaid, and does the interest cover the losses? | Databricks, SQL, PySpark, matplotlib, Power BI |

Open a project's folder and read its README for the business problem, findings, data source and setup steps. New projects will be added to this list.

## Typical Project Structure

The structure varies by project, but a project folder may contain:

```
Databricks-Analytics-Projects/
├── README.md
└── Project-Name/
    ├── README.md               # Business problem, findings and setup
    ├── databricks_notebooks/   # Notebooks, numbered in run order
    ├── BRD.pdf                 # Business requirements
    ├── dax_measures.md         # Power BI measures
    └── dashboard.pdf           # Dashboard pages
```

Power BI files that are too large for the repository are attached on the [Releases page](https://github.com/AkashNavale-BI/Databricks-Analytics-Projects/releases). Raw datasets are not stored here. Each project links to its source.

## Tools and Technologies

The toolset varies by project and may include:

- Databricks (Free Edition)
- SQL and Python (PySpark, matplotlib)
- Power BI and DAX
- Git and GitHub for version control and documentation

## How to Explore a Project

1. Open the project folder that interests you.
2. Read its README for the problem, findings and setup steps.
3. View the dashboard PDF, then go through the notebooks in number order.
4. To run it yourself, import the notebooks into your own Databricks workspace and follow the setup steps.

## Data, Credentials and Responsible Sharing

- Only public or demo data is used, with a link to the source.
- Access tokens, passwords and other secrets are never committed.
- Workspace, catalog, warehouse and connection settings belong to one account. Change them to your own before running a project.

## Goals of This Portfolio

- Build practical, end-to-end skills with Databricks and Power BI.
- Write down the decisions, problems and lessons from each project.
- Keep adding new projects and improving the existing ones.

## Author

**Akash Navale**

Focus areas: Databricks · SQL · Python · Power BI
