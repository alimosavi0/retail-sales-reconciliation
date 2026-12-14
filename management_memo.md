# First-quarter sales close review

| Month | Source lines | Gross invoiced GBP | Cancellations GBP | Net invoiced GBP |
|---|---:|---:|---:|---:|
| January | 35,147 | 691,364.56 | (131,364.30) | 560,000.26 |
| February | 27,707 | 523,631.89 | (25,569.24) | 498,062.65 |
| March | 36,748 | 717,639.36 | (34,372.28) | 683,267.08 |

March net invoiced increased **£185,204.43** from February. Gross invoiced increased £194,007.47, offset by £8,803.04 in additional cancellations. Among the largest increases by stock code were the three-tier cake stand (22423, up £6,364.56) and party bunting (47566, up £4,750.37). See the [monthly reconciliation](reports/monthly_reconciliation.csv) and [stock code totals](reports/stock_code_totals.csv).

**Review January's gross activity before comparing volumes.** Invoice 541431 at source row 61621 recorded £77,183.60 for 74,215 units of stock code 23166. Cancellation C541433 at row 61626 offsets the same amount. The original invoice is the only candidate under the matching rules. The two entries contribute £0 net but account for about 59% of January's reported cancellation value. See the [cancellation review](reports/cancellation_review.csv).

**Review fee-related entries before treating invoice activity as product revenue.** The January lines C540117 and C540118 at rows 43704 and 43705 carry stock code AMAZONFEE and total £33,341.73 in negative invoice activity. Both lack a customer ID. Obtain supporting records before deciding how to present the fees. The report retains them under the invoice-sign rules. See the [source lines](reports/source_lines.csv).

All nine reconciliation differences are zero. The quarter contains 513 lines classified for review with a signed value of £0.00. Of 1,875 cancellation lines, 824 had no unique candidate, including lines with a missing customer ID. A candidate is a starting point for review. See the [exception log](reports/exceptions.csv).
