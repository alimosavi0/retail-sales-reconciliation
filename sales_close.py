"""Reconcile invoice lines from the original UCI Online Retail II workbook."""

import csv
import hashlib
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "online_retail_II.xlsx"
REPORTS = ROOT / "reports"
NAMESPACE = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
SHEET = "Year 2010-2011"
MONTHS = ("2011-01", "2011-02", "2011-03")
EPOCH = datetime(1899, 12, 30)
ZERO = Decimal("0")
PRECISION = Decimal("0.0001")
SOURCE_COLUMNS = [
    "Invoice", "StockCode", "Description", "Quantity", "InvoiceDate",
    "Price", "Customer ID", "Country",
]
CATEGORIES = ("gross_invoiced", "cancellation", "review")


def worksheet_rows():
    """Read the ZIP/XML backing the workbook and preserve Excel row numbers."""
    with ZipFile(SOURCE) as workbook:
        metadata = ET.fromstring(workbook.read("xl/workbook.xml"))
        sheets = metadata.find(NAMESPACE + "sheets")
        if sheets[1].get("name") != SHEET:
            raise ValueError(f"Expected {SHEET} on the second worksheet.")
        strings_xml = ET.fromstring(workbook.read("xl/sharedStrings.xml"))
        strings = ["".join(item.itertext()) for item in strings_xml]
        with workbook.open("xl/worksheets/sheet2.xml") as cells:
            for _, element in ET.iterparse(cells, events=("end",)):
                if element.tag != NAMESPACE + "row":
                    continue
                values = [""] * 8
                for cell in element:
                    value = cell.findtext(NAMESPACE + "v", "")
                    if cell.get("t") == "s":
                        value = strings[int(value)]
                    column = ord(cell.get("r")[0]) - ord("A")
                    values[column] = value
                row_number = int(element.get("r"))
                element.clear()
                if row_number == 1:
                    if values != SOURCE_COLUMNS:
                        raise ValueError(f"Unexpected columns: {values}")
                    continue
                yield row_number, values


def excel_text(value):
    """Keep source text from being evaluated as formulas when opened in Excel."""
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def save_csv(name, header, rows):
    with (REPORTS / name).open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def totals():
    return dict.fromkeys(CATEGORIES, ZERO)


def run():
    # Earlier December sales on this worksheet are available as matching history.
    recent_sales = defaultdict(dict)
    seen = {}
    source_totals = dict.fromkeys(MONTHS, ZERO)
    monthly = {month: totals() for month in MONTHS}
    counts = {month: Counter() for month in MONTHS}
    invoice_totals = defaultdict(totals)
    sku_totals = defaultdict(totals)
    descriptions = {}
    line_rows, exceptions, cancellations = [], [], []

    for row_number, values in worksheet_rows():
        invoice, sku, description, raw_quantity, serial, raw_price, customer, country = values
        # Round Excel's floating-point date representation to the nearest second.
        date = EPOCH + timedelta(seconds=round(Decimal(serial) * 86400))
        month = date.strftime("%Y-%m")
        if month > MONTHS[-1]:
            continue
        quantity = int(raw_quantity)
        price = Decimal(raw_price).quantize(PRECISION)
        if abs(Decimal(raw_price) - price) > Decimal("0.00000001"):
            raise ValueError(f"Unit price precision exceeds four decimal places at row {row_number}.")
        amount = quantity * price
        cancellation_code = invoice.upper().startswith("C")
        if invoice.isdigit() and sku and quantity > 0 and price > 0:
            category = "gross_invoiced"
        elif cancellation_code and sku and quantity < 0 and price > 0:
            category = "cancellation"
        else:
            category = "review"

        match_key = (customer, sku, price)
        if category == "gross_invoiced" and customer:
            history = recent_sales[match_key]
            if invoice in history:
                sale_date, sale_units, first_row = history[invoice]
                history[invoice] = (min(sale_date, date), sale_units + quantity, first_row)
            else:
                history[invoice] = (date, quantity, row_number)
        if month not in monthly:
            continue

        source_totals[month] += amount
        monthly[month][category] += amount
        counts[month][category] += 1
        invoice_totals[(month, invoice)][category] += amount
        sku_totals[(month, sku)][category] += amount
        if description:
            descriptions.setdefault(sku, description)

        flags = []
        if not customer:
            flags.append("missing_customer_id")
        if not description:
            flags.append("missing_description")
        if not invoice or not sku:
            flags.append("missing_invoice_or_stock_code")
        if price <= 0:
            flags.append("nonpositive_unit_price")
        if category == "review":
            flags.append("classification_review")
        signature = tuple(values)
        first_occurrence = seen.setdefault(signature, row_number)
        if first_occurrence != row_number:
            flags.append("possible_exact_duplicate")

        if category == "cancellation":
            candidates = [] if not customer else [
                (sale_invoice, first_row)
                for sale_invoice, (sale_date, sale_units, first_row) in recent_sales[match_key].items()
                if sale_date < date and sale_units >= -quantity
            ]
            status = "missing_customer" if not customer else {
                0: "no_candidate", 1: "one_candidate"
            }.get(len(candidates), "multiple_candidates")
            counts[month][status] += 1
            cancellations.append([
                SHEET, row_number, month, excel_text(invoice), excel_text(sku), customer,
                quantity, amount, status, len(candidates),
                " | ".join(f"{candidate} (row {source_row})" for candidate, source_row in candidates),
            ])
            if status != "one_candidate":
                flags.append(f"cancellation_{status}")

        line_rows.append([
            SHEET, row_number, date.isoformat(sep=" "), excel_text(invoice), excel_text(sku),
            excel_text(description), quantity, price, excel_text(customer), excel_text(country),
            amount, category, " | ".join(flags),
        ])
        for flag in flags:
            exceptions.append([
                SHEET, row_number, month, excel_text(invoice), excel_text(sku),
                flag, category, amount, first_occurrence if flag == "possible_exact_duplicate" else "",
            ])

    summary = []
    for month in MONTHS:
        values = monthly[month]
        net = values["gross_invoiced"] + values["cancellation"]
        explained = net + values["review"]
        invoice_total = sum(sum(v.values()) for (period, _), v in invoice_totals.items() if period == month)
        sku_total = sum(sum(v.values()) for (period, _), v in sku_totals.items() if period == month)
        check_amounts = [source_totals[month] - value for value in (explained, invoice_total, sku_total)]
        if not sum(counts[month][key] for key in CATEGORIES) or any(check_amounts):
            raise ValueError(f"Reconciliation failed for {month}: {check_amounts}")
        summary.append([
            month, sum(counts[month][key] for key in CATEGORIES),
            counts[month]["gross_invoiced"], counts[month]["cancellation"], counts[month]["review"],
            values["gross_invoiced"], values["cancellation"], net, values["review"],
            source_totals[month], *check_amounts,
        ])

    REPORTS.mkdir(exist_ok=True)
    save_csv("monthly_reconciliation.csv", [
        "Month", "Source lines", "Gross invoice lines", "Cancellation lines", "Review lines",
        "Gross invoiced GBP", "Cancellations signed GBP", "Net invoiced GBP", "Review signed GBP",
        "Source signed GBP", "Classification difference GBP", "Invoice rollup difference GBP",
        "Stock code rollup difference GBP",
    ], summary)
    save_csv("source_lines.csv", [
        "Worksheet", "Excel row", "Invoice date", "Invoice", "Stock code", "Description",
        "Quantity", "Unit price GBP", "Customer ID", "Country", "Signed GBP", "Category", "Flags",
    ], line_rows)
    save_csv("exceptions.csv", [
        "Worksheet", "Excel row", "Month", "Invoice", "Stock code", "Flag", "Category",
        "Signed GBP", "First matching Excel row",
    ], exceptions)
    save_csv("cancellation_review.csv", [
        "Worksheet", "Excel row", "Month", "Invoice", "Stock code", "Customer ID",
        "Quantity", "Signed GBP", "Matching status", "Candidate count", "Candidate invoices and rows",
    ], cancellations)
    rollup_columns = ["Gross invoiced GBP", "Cancellations signed GBP", "Net invoiced GBP", "Review signed GBP"]

    def amounts(values):
        gross, cancelled, review = (values[key] for key in CATEGORIES)
        return [gross, cancelled, gross + cancelled, review]

    save_csv("invoice_totals.csv", ["Month", "Invoice", *rollup_columns], [
        [month, excel_text(invoice), *amounts(values)]
        for (month, invoice), values in sorted(invoice_totals.items())
    ])
    save_csv("stock_code_totals.csv", ["Month", "Stock code", "Description", *rollup_columns], [
        [month, excel_text(sku), excel_text(descriptions.get(sku, "")), *amounts(values)]
        for (month, sku), values in sorted(sku_totals.items())
    ])
    with SOURCE.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    (REPORTS / "source_sha256.txt").write_text(f"{digest}  {SOURCE.name}\n", encoding="utf-8")
    for row in summary:
        print(f"{row[0]}  {row[1]:,} source lines  GBP {row[7]:,.2f} net invoiced")
    print("All 9 monetary reconciliation checks passed.")


if __name__ == "__main__":
    run()
