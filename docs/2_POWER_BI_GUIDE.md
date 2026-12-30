# How the Power BI report is built

The report was built in the browser (Power BI service), so it also works without a Windows computer. It is in *My workspace*
under the name **Supplier Delivery Control**. Sharing the online report needs a Pro licence, so this repository
shows screenshots.

![The finished report](power_bi_report.png)

## 1. Load the data

1. Upload `powerbi-data/supplier_deliveries_powerbi.xlsx` to the SharePoint site. It has five sheets: `deliveries`, `errors`, `cases`,
   `suppliers` and `dates`. The sheet `dates` has one row for each day from 2013 to 2015, with year and month.
2. In Power BI, create a semantic model from this Excel file and select the five sheets.
3. In Power Query, check the types: dates are *Date*, quantities and `days_late` are *Whole number*.
   In `suppliers`, make sure the first row is used as the header.

## 2. Model

Create these relationships (one-to-many, single direction):

- `suppliers[supplier_id]` to `deliveries`, `errors` and `cases`
- `dates[Date]` to `planned_date` in `deliveries`, `errors` and `cases`

This is a star schema: two small tables that filter three large ones. If Power BI created other relationships by itself,
for example between `deliveries` and `cases`, delete them first. Otherwise you get the error "ambiguous paths".
Refresh the model after you add relationships.

## 3. Measures

```
Delivery lines = COUNTROWS(deliveries)
On-time rate = DIVIDE(CALCULATE([Delivery lines], deliveries[days_late] = 0), [Delivery lines])
Complete rate = DIVIDE(COUNTROWS(FILTER(deliveries, deliveries[delivered_qty] = deliveries[ordered_qty])), [Delivery lines])
Error rows = COUNTROWS(errors)
Error rate = DIVIDE(COUNTROWS(errors), COUNTROWS(errors) + [Delivery lines])
Average days late = CALCULATE(AVERAGE(deliveries[days_late]), deliveries[days_late] > 0)
Open cases = CALCULATE(COUNTROWS('cases'), 'cases'[status] = "Open")
On-time rate 3 months = CALCULATE([On-time rate], DATESINPERIOD(dates[Date], MAX(dates[Date]), -3, MONTH))
```

Write `cases` in quotes, otherwise DAX shows a syntax error.

Without any filter you must see these numbers. They come from the SQL database:

| Measure | Value |
|---|---|
| Delivery lines | 2,009 |
| On-time rate | 95.9% |
| Complete rate | 96.6% |
| Error rate | 3.1% |
| Average days late | 12.6 |
| Open cases | 33 |

## 4. Page layout

1. **Top:** title, filters for year and supplier, and cards for on-time rate, complete rate, error rate, average days late and open cases.
2. **Middle left:** line chart of *On-time rate 3 months* by `dates[Date]` (year, quarter, month). Its axis does not start at 0.
3. **Middle right:** column chart of *On-time rate* by supplier.
4. **Bottom:** bar chart of *Error rows* by `reason`, and a table of the open cases.

The note on the page says which data is real: "Late deliveries are real data from USAID. Data errors and short deliveries are made up."

## Test the filters

| Filter | On-time rate | Complete rate | Error rate | Open cases |
|---|---|---|---|---|
| SUP-01 | 99.4% | 98.3% | 3.8% | 3 |
| SUP-01 and 2013 | 98.4% | 100.0% | 7.2% | none |

## What you will see

- On-time rate per year: 2013: 91.8%, 2014: 97.9%, 2015: 96.7%.
- SUP-09 is the main problem: 80.3% on time over 320 lines, and 63 of all 83 late lines.
- SUP-12 has few late lines, but they were 49 days late on average.

## Optional: use the live lists

**Get data > SharePoint Online List** connects the report to the lists that your flow fills. Use it as a second file, because
the lists hold only the demo rows.
