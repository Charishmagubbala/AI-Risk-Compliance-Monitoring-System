from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from werkzeug.utils import secure_filename
from io import BytesIO, StringIO
import csv
from database import init_db, save_analysis, get_dashboard_data, get_transactions, get_audit_logs
from risk_engine import analyze_csv

app = Flask(__name__)
app.secret_key = "change-this-development-secret"
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {"csv"}

init_db()

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def dashboard():
    data = get_dashboard_data()
    return render_template("dashboard.html", data=data)

@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("file")
    if not file or not file.filename:
        flash("Choose a CSV file first.", "error")
        return redirect(url_for("dashboard"))
    if not allowed_file(file.filename):
        flash("Only CSV files are supported.", "error")
        return redirect(url_for("dashboard"))
    try:
        content = file.read().decode("utf-8-sig")
        result = analyze_csv(content)
        batch_id = save_analysis(secure_filename(file.filename), result)
        flash(f"Analysis complete: {len(result['records'])} transactions reviewed.", "success")
        return redirect(url_for("transactions", batch_id=batch_id))
    except (ValueError, UnicodeDecodeError) as exc:
        flash(str(exc), "error")
        return redirect(url_for("dashboard"))
    except Exception as exc:
        app.logger.exception("Upload processing failed")
        flash("The file could not be processed. Check the CSV format and try again.", "error")
        return redirect(url_for("dashboard"))

@app.route("/transactions")
def transactions():
    batch_id = request.args.get("batch_id", type=int)
    rows = get_transactions(batch_id=batch_id)
    return render_template("transactions.html", rows=rows, batch_id=batch_id)

@app.route("/reports.csv")
def export_report():
    batch_id = request.args.get("batch_id", type=int)
    rows = get_transactions(batch_id=batch_id)
    output = StringIO()
    fields = ["transaction_id", "transaction_date", "vendor", "amount", "department",
              "risk_score", "risk_level", "risk_reasons", "ml_anomaly"]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        writer.writerow({k: row.get(k, "") for k in fields})
    mem = BytesIO(output.getvalue().encode("utf-8"))
    mem.seek(0)
    return send_file(mem, mimetype="text/csv", as_attachment=True,
                     download_name="risk_compliance_report.csv")

@app.route("/audit")
def audit():
    return render_template("audit.html", logs=get_audit_logs())

@app.route("/sample.csv")
def sample_csv():
    return send_file("data/sample_transactions.csv", as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True)
