# Supplier Delivery Control

Suppliers send Excel files with mistakes, and late deliveries are noticed too late. This project checks every file automatically,
sends late or incomplete deliveries to a manager for approval, and shows in Power BI which suppliers cause the problems.

**Tools:** Power Automate, SharePoint, Approvals, Power BI (DAX, Power Query, star schema), SQL (SQLite), Python (pandas), pytest, Excel

```mermaid
flowchart LR
  X[Supplier Excel file] --> F{Power Automate:<br>check every row}
  F -- good --> D[(SharePoint list<br>Deliveries)]
  F -- bad --> E[(Errors)]
  F -- late or short --> C[(Cases)] --> A[Manager approval,<br>reminder after 2 days]
  D --> R[Monday report]
  X --> P[Python: same checks] --> S[(SQL database)] --> B[Power BI report]
  M[Supplier message] --> G[AI agent] --> H[Person approves the draft]
  S --> G
```

Power Automate runs the daily process. Python and SQL analyse all files with the same rules and feed Power BI.
The Power BI report shows the checked history from 2013 to 2015. It is not connected to the live SharePoint lists.

## Results

| What | Result |
|---|---|
| Files and rows checked | 139 Excel files, 2,074 rows, 15 suppliers |
| Planted data errors found | 65 of 65, and no good row was rejected |
| Late or short deliveries turned into cases | 148 |
| On-time rate | 95.9% (83 of 2,009 lines late) |
| Main cause | One supplier, SUP-09, has 63 of the 83 late lines (76%) |
| Where exactly | SUP-09 deliveries to Nigeria are 4% of all lines, but 51% of the late lines (42 of 83) |
| Without SUP-09 | The on-time rate would be 98.8% |
| Value of late orders | $18.5 million, 9.6% of the order value |

The delays are real, but the data shows only where they happen and not why. The data errors and short deliveries are made up, see [Data](#data).
The project was not used in a company, so there is no measured time or cost saving.

## Power Automate flows

| Flow | Starts when | What it does |
|---|---|---|
| 1. Delivery check | A new Excel file arrives in SharePoint | Checks each row for missing values, impossible quantities and duplicates. Saves good rows, bad rows with a reason, and opens a case for late or short deliveries. If the file cannot be read, it writes a failure message |
| 2. Case approval | A new case is created | Asks the manager to approve or reject. Sets the case to Accepted or Escalated and saves the comment. Writes a reminder after 2 days without an answer |
| 3. Monday report | Every Monday at 08:00 | Counts deliveries, errors and open cases of the last 7 days, calculates the on-time rate and saves the report |

Messages go to a SharePoint list and not to email. Step by step: [Power Automate guide](docs/1_POWER_AUTOMATE_GUIDE.md).

### Flow tests

All 12 test cases passed on 30 December 2026. For each one the expected result was written down first and then compared with what the flow did.

| Flow | Tested cases |
|---|---|
| 1. Delivery check | Good rows, missing order number, more delivered than ordered, duplicate, 20 days late, 3 pieces missing, file without a table |
| 2. Case approval | Approve, reject with a comment, no answer (reminder), quick answer (no reminder) |
| 3. Monday report | Numbers in the report match the lists |

The waiting time was shortened for the reminder tests. In normal use it is 2 days. The test rows were deleted afterwards.

The full list with expected and actual results is in [flow_tests.csv](powerbi-data/flow_tests.csv).

## Power BI

There are two reports on one data model.

### Supplier Delivery Insights (detailed, 6 pages)

**1. Overview:** key message in words, six key figures, on-time rate against a 95% target, late value by month and country.

![Overview page](docs/power_bi/1_overview.png)

**2. Suppliers:** a line chart with the score out of 100 for each supplier, sorted from best to worst, late and on-time lines per supplier, and money at risk.

![Suppliers page](docs/power_bi/2_suppliers.png)

**3. Causes of delay:** a tree to click through supplier, country, shipment mode and item. A click on **+** splits a bar further.

![Causes of delay page](docs/power_bi/3_causes_of_delay.png)

**4. Errors and cases:** errors by reason and supplier, open and closed cases, value of missing pieces.

![Errors and cases page](docs/power_bi/4_errors_and_cases.png)

**5. How it works:** the process, and what is real and what is made up.

![How it works page](docs/power_bi/5_how_it_works.png)

**6. Flow tests:** expected and actual result of each test.

![Flow tests page](docs/power_bi/6_flow_tests.png)

### Supplier Delivery Control (first version, 1 page)

5 cards, 3 charts and a table of open cases.

![First report](docs/power_bi_report.png)

### Model and measures

**Model:** star schema. `suppliers` and `dates` filter `deliveries`, `errors` and `cases`. The table `flow_tests` has no relationship,
so test rows never change the business numbers.

**Measures:** 25 DAX measures, plus 3 for the flow test page. The report numbers were compared with SQL and Python and match, also with filters.
Three examples:

```
On-time rate   = DIVIDE(CALCULATE([Delivery lines], deliveries[days_late] = 0), [Delivery lines])
Late value     = CALCULATE([Order value], deliveries[days_late] > 0) + 0
Money at risk  = SUMX(deliveries, IF(deliveries[days_late] > 0, deliveries[ordered_qty],
                 deliveries[ordered_qty] - deliveries[delivered_qty]) * deliveries[unit_price])
```

| File | Content |
|---|---|
| [supplier_deliveries_powerbi.xlsx](powerbi-data/supplier_deliveries_powerbi.xlsx) | The data that Power BI reads |
| [measures.tmdl](powerbi-data/measures.tmdl) | All 25 DAX measures and the calculated columns |
| [flow_tests.tmdl](powerbi-data/flow_tests.tmdl) | Table and measures of the flow test page |
| [Guide 1](docs/2_POWER_BI_GUIDE.md) and [guide 2](docs/3_POWER_BI_VERSION_2.md) | How both reports are built, with the expected numbers |

The reports were built in the browser version of Power BI, so there is no `.pbix` file here.

**Money at risk** is an estimate: the full value of each late line plus the value of missing pieces in lines that came on time.
It is not a real loss. The 95% target and the weights of the supplier score (50% on time, 25% complete, 25% without errors) are my own assumptions.

## Run the Python part

You need Python 3.11 or newer. Open a terminal in this folder:

```
python -m pip install -r requirements.txt
python -m sdc load
python -m sdc kpi
python -m pytest
```

`load` checks the files in `incoming/`, fills `delivery.db` and writes the tables for Power BI. Files that were loaded before
are skipped. To start again, delete `delivery.db`. `python -m sdc prepare` creates the Excel files again from the raw data.
There are 34 automated tests, and all pass.

## AI agent

The agent sorts supplier messages, looks up the order and drafts a reply. A person approves each draft.
**It has not been measured with a real AI model yet.** The code is tested with a scripted model.

```
python -m sdc evaluate --rules   # simple keyword rules, no key needed
python -m sdc evaluate           # AI model, compared with the correct answers
python -m sdc agent              # draft the replies
python -m sdc review             # approve or reject each draft
```

For the AI model, copy `.env.example` to `.env` and enter a free key from https://console.groq.com. The 24 supplier
messages and the matching order data are then sent to Groq.

- The agent can only read, and only orders of the supplier who wrote the message.
- Code checks each answer. A reply with a link, a wrong order number or a number without a source is rejected.
- If the model fails, the keyword rules take over and the draft is marked for attention.
- Approved replies are saved in `outbox/`. Nothing is ever sent.

The keyword rules get 22 of 24 right. That number is flattering, because the same author wrote the messages and the keywords.

## Folders

| Folder | Content |
|---|---|
| `sdc/` | Python code: checks, loading, AI agent |
| `sql/` | Database tables and KPI views |
| `tests/` | Automated tests |
| `incoming/` | 139 supplier Excel files |
| `flow-demo/` | Small files to try the flows |
| `powerbi-data/` | Data, measures and test results for Power BI |
| `docs/` | Guides and screenshots |
| `messages/` | 24 made-up supplier messages |
| `data/` | Raw data, its source and the list of planted errors |

## Data

Real USAID delivery data from 2013 to 2015, with made-up errors, short deliveries, case statuses and emails.
Source: USAID, [Supply Chain Shipment Pricing Data](https://data.usaid.gov/d/a3rc-nmf6). The data was changed for this project, and every change is listed in
[planted_changes.csv](data/planted_changes.csv). USAID has not checked or approved this project.
The licence information of the source is contradictory. Read [data/SOURCE.md](data/SOURCE.md) before you reuse the data.
