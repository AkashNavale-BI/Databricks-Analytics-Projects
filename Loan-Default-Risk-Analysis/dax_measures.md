# DAX measures

Copied from the Power BI model. `fact_loans` connects to `dim_grade`, `dim_purpose`, `dim_state`, `dim_risk_band` and `dim_date`, many to one, with filters flowing one way.

## Loan book

```dax
Total Loans = COUNTROWS( fact_loans )

Funded Amount = SUM ( fact_loans[funded_amnt] )

Avg Loan Amount = AVERAGE ( fact_loans[loan_amnt] )

Avg Interest Rate = AVERAGE ( fact_loans[int_rate] )
```

## Default, loss and return

```dax
Closed Loans = SUM ( fact_loans[is_closed] )

Defaulted Loans = SUM ( fact_loans[is_default] )

Default Rate = DIVIDE ( [Defaulted Loans], [Closed Loans] )

Closed Funded Amount = CALCULATE ( [Funded Amount], fact_loans[is_closed] = 1 )

Net Loss = SUM ( fact_loans[net_loss])

Loss Rate = DIVIDE ( [Net Loss], [Closed Funded Amount] )

Net Return = SUM ( fact_loans[net_return] )

Net Return % = DIVIDE ( [Net Return], [Closed Funded Amount] )
```

## Shares and comparisons

```dax
High Risk Loan % =
-- meant for a card, not for a visual split by risk band 
DIVIDE (
 CALCULATE ( [Total Loans], KEEPFILTERS ( dim_risk_band[risk_band] = "High" ) ),
 [Total Loans]
)

Share of Loans = DIVIDE ( [Total Loans], CALCULATE ( [Total Loans], ALLSELECTED () ) )

Share of Net Loss = DIVIDE ( [Net Loss], CALCULATE ( [Net Loss], ALLSELECTED () ) )

Overall Default Rate = CALCULATE ( [Default Rate], ALLSELECTED () )

Default Rate vs Overall = [Default Rate] - [Overall Default Rate]
```

## Over time

```dax
Funded Amount LY = CALCULATE ( [Funded Amount], SAMEPERIODLASTYEAR ( dim_date[Date] ) )

Funded YoY % =
VAR LastYear = [Funded Amount LY]
RETURN
 DIVIDE ( [Funded Amount] - LastYear, LastYear )

Cumulative Funded Amount =
CALCULATE (
 [Funded Amount],
 FILTER ( ALL ( dim_date[Date] ), dim_date[Date] <= MAX ( dim_date[Date] ) )
)
```

## Date table and calculated column

```dax
dim_date =
ADDCOLUMNS (
 CALENDAR ( DATE ( 2007, 1, 1 ), DATE ( 2018, 12, 31 ) ),
 "Year", YEAR ( [Date] ),
 "Month No", MONTH ( [Date] ),
 "Month", FORMAT ( [Date], "MMM" ),
 "Quarter", "Q" & QUARTER ( [Date] ),
 "Year Month", FORMAT ( [Date], "MMM yyyy" ),
 "Year Month No", YEAR ( [Date] ) * 100 + MONTH ( [Date] )
)

-- column in fact_loans
Term Label = fact_loans[term_months] & " months"
```
