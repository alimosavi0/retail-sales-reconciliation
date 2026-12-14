# Retail sales close | January to March 2011

This project reconciles three months of real UK retail invoice lines in GBP. It demonstrates source-to-report traceability, cancellation review, and month-end data quality checks. It measures invoice activity. Cash receipts, physical returns, and inventory costs require additional records.

Start with the [management memo](management_memo.md) for the results and examples you can trace back to the original workbook.

## Run the close

Open PowerShell in this folder and run `py -3 sales_close.py` with Python 3.11 or newer. The script uses the standard library and reads the original Excel workbook as ZIP/XML, so it needs no spreadsheet packages. It rebuilds the files under `reports/`.

| Report | What to look for |
|---|---|
| [Monthly reconciliation](reports/monthly_reconciliation.csv) | Gross invoiced, signed cancellations, net invoiced, amounts in review, and three control differences per month |
| [Source lines](reports/source_lines.csv) | Original worksheet and row, transaction detail, classification, and review flags |
| [Exceptions](reports/exceptions.csv) | Data quality flags, with one row per flag. A source line may be flagged more than once. |
| [Cancellation review](reports/cancellation_review.csv) | Candidate prior invoices and original row numbers |
| [Invoice totals](reports/invoice_totals.csv) and [stock code totals](reports/stock_code_totals.csv) | Monthly drilldowns that reconcile to the full signed source amount |
| [Source checksum](reports/source_sha256.txt) | SHA-256 fingerprint of the original workbook used to build the reports |

## Posting and review rules

- Gross invoiced lines have a numeric invoice identifier, a stock code, positive quantity, and positive price. C-prefixed invoices with negative quantities, a stock code, and positive price are counted as cancellations. Everything else goes to classification review. The review balance is signed, so offsetting items may reduce it.
- The amount is quantity times unit price. Prices are normalized to four decimal places to remove Excel floating-point noise. The CSVs retain that precision for reconciliation. Net invoiced is gross invoiced plus signed cancellations.
- Missing customer IDs and possible exact duplicate lines are flagged and retained in the totals. Repeated lines can be legitimate. Verify each against supporting records before changing its treatment.
- A cancellation candidate requires the same customer, stock code, and unit price on an earlier invoice with enough units. The search uses prior sales on the same worksheet, including December 2010. The source has no original-invoice field and the script does not reserve quantities across cancellations. Candidate matches are leads for review. Unmatched and ambiguous cancellations still count in the signed cancellation total.
- The source, invoice, and stock code amounts are reconciled monthly. Zero differences show that the classifications and rollups account for the imported values. They do not establish that the source invoices were valid.

## Source

Daqing Chen, *Online Retail II* (2012), UCI Machine Learning Repository, [DOI 10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D). Licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original workbook is included unmodified. The reports extract records dated January through March 2011 from the `Year 2010-2011` worksheet and add calculated columns and classifications.
