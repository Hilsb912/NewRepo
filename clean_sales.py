import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path


SOURCE = Path(__file__).resolve().parent / "messy_sales.csv"
OUTPUT = Path(__file__).resolve().parent.parent / "CleanData" / "clean_sales.csv"

PRODUCTS = {
    "laptop stand": ("Laptop Stand", "Accessories"),
    "wireless mouse": ("Wireless Mouse", "Accessories"),
    "usb-c dock": ("USB-C Dock", "Hardware"),
    "webcam": ("Webcam", "Hardware"),
    "headset": ("Headset", "Accessories"),
}
QUANTITY_WORDS = {"three": 3}
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y")


def clean_date(value: str) -> str:
    value = value.strip()
    if not value:
        return ""
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(value, date_format).strftime("%Y-%m-%d")
        except ValueError:
            pass
    raise ValueError(f"Unrecognized date: {value!r}")


def clean_quantity(value: str) -> str:
    value = value.strip().lower()
    if not value:
        return ""
    if value in QUANTITY_WORDS:
        return str(QUANTITY_WORDS[value])
    try:
        quantity = Decimal(value)
    except InvalidOperation as error:
        raise ValueError(f"Unrecognized quantity: {value!r}") from error
    if quantity != quantity.to_integral_value():
        raise ValueError(f"Quantity must be a whole number: {value!r}")
    return str(int(quantity))


def clean_price(value: str) -> str:
    value = value.strip().replace("£", "").replace(",", "")
    if not value:
        return ""
    try:
        return f"{Decimal(value):.2f}"
    except InvalidOperation as error:
        raise ValueError(f"Unrecognized unit price: {value!r}") from error


def clean_row(row: dict[str, str]) -> dict[str, str]:
    cleaned = {key: value.strip() for key, value in row.items()}
    product_key = cleaned["Product"].lower()
    product_info = PRODUCTS.get(product_key)
    if product_info:
        cleaned["Product"], cleaned["Category"] = product_info
    else:
        cleaned["Product"] = cleaned["Product"].title()
        cleaned["Category"] = cleaned["Category"].title()

    cleaned["Date"] = clean_date(cleaned["Date"])
    cleaned["Region"] = cleaned["Region"].title()
    cleaned["Salesperson"] = cleaned["Salesperson"].title()
    cleaned["Quantity"] = clean_quantity(cleaned["Quantity"])
    cleaned["Unit_Price"] = clean_price(cleaned["Unit_Price"])
    return cleaned


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with SOURCE.open("r", newline="", encoding="utf-8-sig") as source_file:
        reader = csv.DictReader(source_file)
        if reader.fieldnames is None:
            raise ValueError(f"CSV has no header: {SOURCE}")
        fieldnames = reader.fieldnames
        seen_rows: set[tuple[str, ...]] = set()
        cleaned_rows = []
        for row in reader:
            cleaned = clean_row(row)
            row_key = tuple(cleaned[field] for field in fieldnames)
            if row_key not in seen_rows:
                seen_rows.add(row_key)
                cleaned_rows.append(cleaned)

    with OUTPUT.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cleaned_rows)

    print(f"Wrote {len(cleaned_rows)} cleaned rows to {OUTPUT}")


if __name__ == "__main__":
    main()
