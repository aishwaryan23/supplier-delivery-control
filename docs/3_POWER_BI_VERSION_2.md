# The detailed Power BI report: Supplier Delivery Insights

This is the second report. It uses the same data model as the first one, *Supplier Delivery Control*, which stays as it is.

| | |
|---|---|
| ![Overview](power_bi/1_overview.png) | ![Suppliers](power_bi/2_suppliers.png) |
| ![Causes of delay](power_bi/3_causes_of_delay.png) | ![Errors and cases](power_bi/4_errors_and_cases.png) |
| ![How it works](power_bi/5_how_it_works.png) | ![Flow tests](power_bi/6_flow_tests.png) |

## Pages

1. **Overview:** key message in words, six cards (on-time rate, perfect orders, late value, late value share, money at risk, open cases),
   on-time rate over 3 months with the 95% target, late value per month, share of late lines by supplier, late value by country.
2. **Suppliers:** line chart of the score for each supplier, best first, with scores below 95 in orange (the axis does not start at 0), late and on-time lines per supplier,
   money at risk per supplier.
3. **Causes of delay:** a tree that splits the late lines by supplier, country, shipment mode or item, length of the delays, late lines by country,
   on-time rate by shipment mode.
4. **Errors and cases:** five cards, errors by reason and supplier, open and closed cases, value of missing pieces.
5. **How it works:** the process in five steps, and what is real, made up or an assumption.
6. **Flow tests:** each test of the three flows with expected and actual result. The table `flow_tests` has no relationship to the other
   tables, so test rows never change the business numbers.

The design is the Power BI theme *Dark* with light text. Pages 1 to 4 have filters for year and supplier.

## Numbers the report must show (calculated with Python)

| Filter | On-time | Perfect orders | Late lines | Order value | Late value | Late share | Missing value | Suppliers below 95% |
|---|---|---|---|---|---|---|---|---|
| none | 95.9% | 92.6% | 83 | $193,759,057 | $18,519,088 | 9.6% | $1,760,912 | 4 |
| 2013 | 91.8% | 89.3% | 45 | $76,237,194 | $9,209,296 | 12.1% | $357,262 | 2 |
| 2014 | 97.9% | 94.7% | 18 | $70,122,381 | $6,290,762 | 9.0% | $1,032,532 | 3 |
| 2015 | 96.7% | 92.8% | 20 | $47,399,482 | $3,019,030 | 6.4% | $371,119 | 1 |
| SUP-09 | 80.3% | 77.2% | 63 | $70,993,375 | $16,339,046 | 23.0% | $300,763 | 1 |
| SUP-09, Nigeria | 50.6% | 49.4% | 42 | $34,694,692 | $13,580,866 | 39.1% | $39,783 | 1 |

Delay groups: 1,926 on time, 54 with 1 to 7 days, 11 with 8 to 14 days, 18 with more than 14 days.

## Supplier scorecard: expected values

Score = 50% on-time rate + 25% complete rate + 25% rows without errors. The weights are my own assumption.

| Rank | Supplier | Lines | On-time | Complete | Error rate | Score | Money at risk |
|---|---|---|---|---|---|---|---|
| 1 | SUP-04 | 51 | 100.0% | 98.0% | 0.0% | 99.5 | $3,116 |
| 2 | SUP-05 | 26 | 100.0% | 96.2% | 0.0% | 99.0 | $13,893 |
| 3 | SUP-11 | 295 | 99.7% | 97.3% | 2.6% | 98.5 | $8,011 |
| 4 | SUP-10 | 320 | 100.0% | 96.6% | 3.0% | 98.4 | $1,396 |
| 5 | SUP-15 | 147 | 100.0% | 97.3% | 3.9% | 98.3 | $5,984 |
| 6 | SUP-01 | 176 | 99.4% | 98.3% | 3.8% | 98.3 | $114,885 |
| 7 | SUP-06 | 197 | 99.0% | 96.4% | 3.0% | 97.9 | $1,351,519 |
| 8 | SUP-07 | 32 | 100.0% | 96.9% | 5.9% | 97.7 | $9,494 |
| 9 | SUP-14 | 21 | 100.0% | 90.5% | 0.0% | 97.6 | $10,045 |
| 10 | SUP-03 | 37 | 100.0% | 94.6% | 5.1% | 97.4 | $17,484 |
| 11 | SUP-12 | 33 | 93.9% | 100.0% | 0.0% | 97.0 | $205,457 |
| 12 | SUP-08 | 148 | 98.6% | 93.2% | 3.9% | 96.7 | $637,731 |
| 13 | SUP-13 | 28 | 92.9% | 96.4% | 0.0% | 95.5 | $459,928 |
| 14 | SUP-02 | 178 | 94.4% | 96.6% | 4.8% | 95.1 | $771,628 |
| 15 | SUP-09 | 320 | 80.3% | 96.2% | 2.7% | 88.5 | $16,622,810 |

**Money at risk** is an estimate: the full value of each late line, plus the value of missing pieces in lines that came on time.
All suppliers: $20,233,381. It is not a real loss. The shortages and data errors are made up, only the delays are real.
The page must say this next to the figures.

## Main findings

- SUP-09 deliveries to Nigeria are 85 of 2,009 lines, but 42 of the 83 late lines. The other SUP-09 countries have 21 late lines.
- Without SUP-09 the on-time rate would be 98.8%.
- Late orders are worth 9.6% of the order value, although only 4.1% of the lines are late.
- The target of 95% is my own assumption. The missing value comes from short deliveries that are made up, so it is not a real finding.
- 10 lines have a price of 0 in the data, so their value is not counted.

## Formulas

All 25 measures are in [measures.tmdl](../powerbi-data/measures.tmdl). The file also has the calculated columns, for example `Delivery status` (late or on time). The flow test table with its 3 measures is in
[flow_tests.tmdl](../powerbi-data/flow_tests.tmdl). To add them to a model, open **TMDL view** in Power BI, paste the text and click **Apply**.
Then refresh the model.

## What was checked

On 30 December 2026 the numbers in the finished report were compared with the table above and matched: without a filter, for SUP-09, and for SUP-09 in 2013
(74.3% on time, 72.1% perfect orders, $8.7 million late value). All 15 supplier scores match too.
