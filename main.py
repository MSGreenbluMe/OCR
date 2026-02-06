"""FastAPI app — OCR Receipt Scanner."""

import os
import tempfile
from datetime import datetime

import uvicorn
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import config
from ocr.engine import run_ocr, get_pipeline
from parser.extractor import extract_fields
from storage.drive import upload_file as drive_upload
from storage.sheets import append_row

app = FastAPI(title="OCR Receipt Scanner")

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.on_event("startup")
async def startup():
    """Pre-load the OCR pipeline so the first request is fast."""
    try:
        get_pipeline()
    except Exception:
        # Pipeline will lazy-init on first request if startup fails
        pass


@app.get("/")
async def index():
    return FileResponse("static/index.html")


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    # Validate file type
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".heic"):
        raise HTTPException(400, "Nepodporovaný formát. Povolené: JPG, PNG, HEIC.")

    # Save to temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        # 1. OCR
        ocr_text = run_ocr(tmp_path)

        # 2. Extract fields
        data = extract_fields(ocr_text)

        # 3. Upload original to Google Drive
        drive_filename = (
            f"{data.datum}_{data.dodavatel}_{data.suma}{ext}".replace(" ", "_")
        )
        try:
            drive_link = drive_upload(tmp_path, drive_filename)
        except Exception:
            drive_link = ""

        # 4. Append to Google Sheets
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        row = [
            timestamp,
            data.datum,
            data.dodavatel,
            data.ico,
            data.suma,
            data.mena,
            data.typ,
            drive_link,
            data.status,
            data.ocr_raw[:1000],  # truncate raw text for sheet
        ]
        try:
            append_row(row)
        except Exception:
            pass  # Don't fail the request if Sheets is not configured

        return {
            "timestamp": timestamp,
            "datum": data.datum,
            "dodavatel": data.dodavatel,
            "ico": data.ico,
            "suma": data.suma,
            "mena": data.mena,
            "typ": data.typ,
            "drive_link": drive_link,
            "status": data.status,
            "ocr_raw": data.ocr_raw,
        }

    except Exception as e:
        raise HTTPException(500, f"Chyba pri spracovaní: {e}")

    finally:
        os.unlink(tmp_path)


if __name__ == "__main__":
    uvicorn.run("main:app", host=config.HOST, port=config.PORT, reload=True)
