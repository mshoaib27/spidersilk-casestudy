import csv
import io
import os
from datetime import datetime

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-me")

APP_UPLOAD_FOLDER = os.environ.get("APP_UPLOAD_FOLDER", "/app/uploads")
APP_MAX_FILE_SIZE_MB = int(os.environ.get("APP_MAX_FILE_SIZE_MB", "16"))
APP_ALLOWED_EXTENSIONS = set(
    os.environ.get("APP_ALLOWED_EXTENSIONS", "csv").split(",")
)

AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
S3_BUCKET = os.environ.get("S3_BUCKET", "")

app.config["MAX_CONTENT_LENGTH"] = APP_MAX_FILE_SIZE_MB * 1024 * 1024

os.makedirs(APP_UPLOAD_FOLDER, exist_ok=True)

PROCESSED_FILES = []


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in APP_ALLOWED_EXTENSIONS
    )


def parse_csv(raw_bytes):
    """Parse the SOH CSV.

    Format observed in soh.csv:
      - no header row
      - 3 columns: sku, product_name, price
      - every value double-quoted
      - price has inconsistent leading whitespace, e.g. " 450.0000"
    """
    text = raw_bytes.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text), skipinitialspace=True)
    rows = []
    for line in reader:
        if not line or len(line) < 3:
            continue
        sku = line[0].strip()
        name = line[1].strip()
        price = line[2].strip()
        rows.append({"sku": sku, "name": name, "price": price})
    return rows


def upload_to_s3(filename, raw_bytes):
    if not S3_BUCKET:
        return False, "S3_BUCKET not configured"
    try:
        s3 = boto3.client("s3", region_name=AWS_REGION)
        key = f"processed/{datetime.utcnow():%Y/%m/%d}/{filename}"
        s3.put_object(Bucket=S3_BUCKET, Key=key, Body=raw_bytes)
        return True, key
    except (BotoCoreError, ClientError) as exc:
        return False, str(exc)


@app.route("/")
def index():
    return render_template("index.html", processed=PROCESSED_FILES)


@app.route("/health")
def health():
    return {"status": "ok"}, 200


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        flash("No file part in the request.", "error")
        return redirect(url_for("index"))

    file = request.files["file"]
    if file.filename == "":
        flash("No file selected.", "error")
        return redirect(url_for("index"))

    if not allowed_file(file.filename):
        flash("Only .csv files are allowed.", "error")
        return redirect(url_for("index"))

    raw_bytes = file.read()
    rows = parse_csv(raw_bytes)

    s3_ok, s3_result = upload_to_s3(file.filename, raw_bytes)

    PROCESSED_FILES.insert(
        0,
        {
            "filename": file.filename,
            "row_count": len(rows),
            "processed_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
            "s3_ok": s3_ok,
            "s3_key": s3_result if s3_ok else None,
            "s3_error": None if s3_ok else s3_result,
        },
    )

    return render_template(
        "index.html", processed=PROCESSED_FILES, rows=rows, current_file=file.filename
    )


if __name__ == "__main__":
    port = int(os.environ.get("APP_PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
