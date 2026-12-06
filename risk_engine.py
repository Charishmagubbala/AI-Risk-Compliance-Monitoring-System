import csv
import io
import math
from datetime import datetime
from collections import Counter

REQUIRED_COLUMNS = {"transaction_id", "transaction_date", "vendor", "amount", "department"}
OPTIONAL_COLUMNS = {"payment_method", "invoice_id", "approved_by", "vendor_country"}
HIGH_AMOUNT_THRESHOLD = 100000
HIGH_RISK_COUNTRIES = {"XX"}  # Demonstration placeholder only; replace with an approved policy list.

def analyze_csv(csv_text):
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames:
        raise ValueError("The CSV file is empty or has no header row.")
    normalized = {name.strip().lower(): name for name in reader.fieldnames if name}
    missing = REQUIRED_COLUMNS - set(normalized)
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(sorted(missing)))

    raw_rows = []
    for line_no, original in enumerate(reader, start=2):
        row = {k: (original.get(v) or "").strip() for k, v in normalized.items()}
        # Skip completely blank lines.
        if not any(row.values()):
            continue
        try:
            amount = float(row.get("amount", "").replace(",", ""))
            if not math.isfinite(amount) or amount < 0:
                raise ValueError()
        except ValueError:
            raise ValueError(f"Invalid amount on CSV row {line_no}. Amount must be a non-negative number.")
        date_text = row.get("transaction_date", "")
        parsed_date = None
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y"):
            try:
                parsed_date = datetime.strptime(date_text, fmt)
                break
            except ValueError:
                pass
        if not parsed_date:
            raise ValueError(f"Invalid transaction_date on CSV row {line_no}. Use YYYY-MM-DD.")
        raw_rows.append({
            "transaction_id": row.get("transaction_id", ""),
            "transaction_date": parsed_date.strftime("%Y-%m-%d"),
            "vendor": row.get("vendor", ""),
            "amount": amount,
            "department": row.get("department", ""),
            "payment_method": row.get("payment_method", ""),
            "invoice_id": row.get("invoice_id", ""),
            "approved_by": row.get("approved_by", ""),
            "vendor_country": row.get("vendor_country", ""),
        })
    if not raw_rows:
        raise ValueError("No transaction rows were found in the CSV.")

    invoice_counts = Counter(r["invoice_id"].lower() for r in raw_rows if r["invoice_id"])
    analyzed = []
    for r in raw_rows:
        score, reasons, quality = 0, [], []
        if not r["transaction_id"]:
            quality.append("Missing transaction ID")
        if not r["vendor"]:
            quality.append("Missing vendor")
        if not r["department"]:
            quality.append("Missing department")
        if not r["invoice_id"]:
            quality.append("Missing invoice ID")
        if not r["approved_by"]:
            score += 25
            reasons.append("Approval information missing")
        if r["amount"] >= HIGH_AMOUNT_THRESHOLD:
            score += 30
            reasons.append("Transaction meets high-value review threshold")
        if r["invoice_id"] and invoice_counts[r["invoice_id"].lower()] > 1:
            score += 35
            reasons.append("Duplicate invoice ID detected in uploaded file")
        weekday = datetime.strptime(r["transaction_date"], "%Y-%m-%d").weekday()
        if weekday >= 5:
            score += 10
            reasons.append("Transaction dated on a weekend")
        if r["vendor_country"].upper() in HIGH_RISK_COUNTRIES:
            score += 20
            reasons.append("Vendor country matches configured demonstration watchlist")
        if r["payment_method"].lower() in {"cash", "manual"}:
            score += 10
            reasons.append("Manual or cash payment requires review")
        if quality:
            score += min(15, 5 * len(quality))
        r.update({"risk_score": min(100, score), "risk_reasons": reasons,
                  "data_quality_issues": quality, "ml_anomaly": False})
        analyzed.append(r)

    # ML is optional at runtime. It only runs with enough records and numeric features.
    ml_status = "Not run: install scikit-learn and upload at least 10 rows."
    try:
        from sklearn.ensemble import IsolationForest
        import numpy as np
        if len(analyzed) >= 10:
            values = np.array([[math.log1p(r["amount"]),
                                datetime.strptime(r["transaction_date"], "%Y-%m-%d").weekday()]
                               for r in analyzed])
            model = IsolationForest(contamination=0.10, random_state=42)
            predictions = model.fit_predict(values)
            for r, pred in zip(analyzed, predictions):
                if pred == -1:
                    r["ml_anomaly"] = True
                    r["risk_score"] = min(100, r["risk_score"] + 20)
                    r["risk_reasons"].append("ML model flagged an unusual amount/date pattern")
            ml_status = "Isolation Forest executed."
        else:
            ml_status = "Not run: at least 10 rows are required for this demo model."
    except ImportError:
        ml_status = "Not run: scikit-learn is not installed."

    for r in analyzed:
        r["risk_level"] = "High" if r["risk_score"] >= 60 else ("Medium" if r["risk_score"] >= 30 else "Low")
    return {"records": analyzed, "ml_status": ml_status}
