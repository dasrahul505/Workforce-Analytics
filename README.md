# Workforce analytics | Contact centre queue review

Which queue should an operations lead investigate first? This February 2025 case study uses 800 simulated calls across five queues. [Source and data dictionary](https://databasesample.com/datasets/call-centre-dataset-calls-agents-queues-and-abandonment) · Database Sample · CC0.

[**Open the interactive Tableau dashboard**](https://public.tableau.com/app/profile/rahul.das5934/viz/WorkforceAnalytics-ContactCentrePerformance/ContactCentrePerformance) · [Excel report](reports/Operations.xlsx) · [SQL analysis](sql/02_analysis.sql) · [Python pipeline](scripts/run.py)

## Explore the results

Select the **82** late answers in Technical support to see when those calls arrived. The hourly peak falls from 92 calls across all queues to 12 for that selection. Click the same segment again to reset. Hours combine all dates in the sample.

| Offered | Answered | Abandoned | Within 30 seconds | ASA | AHT | FCR |
|---:|---:|---:|---:|---:|---:|---:|
| 800 | 695 | 105 | 509 (63.6%) | 24.8 s | 217.4 s | 73.5% |

## Offline reports

Open dashboard/QueueReview.html in a browser. Filter by queue and date, then reset for the full sample. Open reports/Operations.xlsx for the reporting tables and call log. Both work offline. The workbook is a snapshot. Rerun the script to refresh it.

## What the numbers suggest

- Technical support accounts for 82 of 186 late answers (44.1%) on 27.9% of incoming volume. Start here to investigate the largest number of delays. Compare arrival patterns with shift coverage if schedules become available.
- Complaints has the weakest service level. Of 86 calls, 35 were answered within 30 seconds, 37 later and 14 abandoned. Review routing and case complexity before setting a shorter handling target. First-contact resolution was 83.3% among its 72 answered calls.
- The simulator uses queue-specific wait and handle factors. Differences cannot establish staffing shortages or individual performance. Sparse hourly samples make forecasting unreliable. Attendance, occupancy and survey scores require additional sources.

## How to audit the report

Each call counts once. The 509 on-time answers plus 186 late answers and 105 abandonments reconcile to 800. Service level uses all offered calls as the denominator, including abandonments. The answer rate is 695/800. ASA averages wait_seconds for answered calls. AHT averages handle_seconds as supplied. FCR is the share of answered calls flagged resolved on first contact. Missing agent and handling values on abandonments are expected. Replacing them with zero would understate averages.

## Reproduce

From this extracted directory on macOS with Python 3 installed, run `bash Run.command` in Terminal. It creates a local environment, installs dependencies and rebuilds the outputs from data/raw. Internet is required for package installation. Alternatively run `python -m pip install -r requirements.txt` and `python scripts/run.py` in an active environment. Keep the supplied schema and 30-second threshold. Edit dashboard/template.html for design changes.

The Python script checks IDs and missing values, joins the four files using many-to-one relationships, creates time buckets and compares queue results against SQL. To explore in MySQL 8, use a fresh workforce_demo database and run sql/01_import.sql once followed by sql/02_analysis.sql. The four queries cover queues, hourly demand, agents and caller segments. Automated comparisons use SQLite. Optional dashboard logic check with Node.js runs via `node test.js`.

## Tableau data source

[Call detail](data/processed/call_detail.csv) contains one row per call. The dashboard groups abandoned calls separately, then splits answered calls by whether the wait exceeded 30 seconds. Both charts count records.
