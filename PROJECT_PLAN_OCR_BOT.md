# 🧾 OCR Receipt Scanner — Project Plan

## Čo to je
Webový formulár na upload účteniek/faktúr. Python backend spracuje obrázok cez PaddleOCR PP-StructureV3 (lokálne), uloží originál na Google Drive a zapíše štruktúrované dáta do Google Sheets.

**Princíp: ŽIADNE platené API. Všetko lokálne. Google Drive/Sheets na free tier.**

## Workflow
```
Používateľ nahrá fotku cez web formulár
        ↓
FastAPI backend prijme obrázok
        ↓
PP-StructureV3 spracuje obrázok → štruktúrovaný výstup (lokálne)
        ↓
Extrakcia polí (dátum, suma, dodávateľ, IČO)
        ↓
Originál sa uloží na Google Drive (/OCR_Receipts/)
        ↓
Nový riadok sa zapíše do Google Sheets
        ↓
Používateľ vidí extrahované dáta na webe
```

## Architektúra

```
┌──────────────┐        ┌───────────────────────────────┐
│  Web Upload   │───────▶│  FastAPI Backend (lokálny)     │
│  (HTML/JS)    │◀───────│                                 │
│  index.html   │  JSON  │  - PP-StructureV3 (OCR)        │
└──────────────┘        │  - Google Drive upload           │
                         │  - Google Sheets append          │
                         └───────────────────────────────┘
                                    │              │
                           ┌────────▼───┐  ┌───────▼────────┐
                           │Google Drive │  │ Google Sheets   │
                           │(originals)  │  │ (parsed data)   │
                           └────────────┘  └────────────────┘
```

---

## Google Sheets stĺpce

| Stĺpec | Popis |
|---------|-------|
| Timestamp | Kedy bol záznam spracovaný |
| Dátum | Dátum z účtenky/faktúry |
| Dodávateľ | Názov firmy/obchodu |
| IČO | IČO dodávateľa |
| Suma | Celková suma |
| Mena | EUR/CZK |
| Typ | Účtenka / Faktúra |
| Drive_link | Link na originál obrázok |
| Status | OK / REVIEW |
| OCR_raw | Surový text pre debug |

---

## Tech Stack

- **Python 3.11+**
- **FastAPI + uvicorn** — web server + API
- **PaddlePaddle + PaddleOCR (>=3.2.0, dependency group `doc-parser`)** — PP-StructureV3
- **Google API Python Client (google-api-python-client, google-auth)** — Drive + Sheets
- **python-multipart** — file upload handling

## Inštalácia PaddleOCR 3.x
```bash
pip install "paddleocr[doc-parser]@git+https://github.com/PaddlePaddle/PaddleOCR.git"
```

---

## Štruktúra projektu

```
ocr-receipt-scanner/
├── .env
├── .gitignore
├── requirements.txt
├── credentials.json        # Google service account (NIKDY v gite!)
├── main.py                 # FastAPI app + routes
├── ocr/
│   ├── __init__.py
│   └── engine.py           # PP-StructureV3 wrapper
├── parser/
│   ├── __init__.py
│   └── extractor.py        # Extrakcia polí zo štruktúrovaného OCR výstupu
├── storage/
│   ├── __init__.py
│   ├── drive.py            # Google Drive upload
│   └── sheets.py           # Google Sheets append
├── static/
│   └── index.html          # Web upload formulár (HTML + CSS + JS v jednom)
└── config.py               # Settings, env vars
```

---

## Požiadavky na implementáciu

### FastAPI Backend (main.py)
- `GET /` — servuje `static/index.html`
- `POST /upload` — prijme obrázok, spustí celý flow, vráti JSON s výsledkami
- Pri štarte: inicializovať PP-StructureV3 pipeline (jednorazovo, trvá chvíľu)
- Error handling: ak OCR alebo upload zlyhá → vrátiť zmysluplnú chybu

### OCR Engine (ocr/engine.py)
- Použiť `PPStructureV3` pipeline z PaddleOCR 3.x
```python
from paddleocr import PPStructureV3
pipeline = PPStructureV3()
result = pipeline.predict("receipt.jpg")
```
- Input: image path → Output: štruktúrovaný text/Markdown/JSON
- Pipeline sa inicializuje raz pri štarte servera (nie pri každom requeste)

### Parser/Extractor (parser/extractor.py)
- PP-StructureV3 vráti štruktúrovaný výstup (Markdown s rozpoznaným layoutom)
- Z toho extrahovať:
  - **Suma**: vzory `Celkom`, `Spolu`, `Total`, `K úhrade`, `Celková suma` + číslo
  - **Dátum**: DD.MM.YYYY, DD/MM/YYYY, YYYY-MM-DD
  - **IČO**: 8-ciferné číslo pri texte `IČO`, `ICO`, `IČ`
  - **Dodávateľ**: hlavička dokumentu (prvé riadky)
  - **Mena**: `€`/`EUR` vs `Kč`/`CZK`
  - **Typ**: `Faktúra`/`Faktura` → Faktúra, inak → Účtenka
- Ak pole nenájdené → hodnota `"REVIEW"`, status → `"REVIEW"`

### Google Drive (storage/drive.py)
- Upload obrázku do folderu podľa FOLDER_ID
- Naming: `{YYYY-MM-DD}_{dodavatel}_{suma}.{ext}`
- Vrátiť webViewLink

### Google Sheets (storage/sheets.py)
- Append riadok s dátami + Drive link
- Sheet ID z .env

### Web formulár (static/index.html)
- Jeden HTML súbor (HTML + CSS + JS)
- Drag & drop zóna + file picker
- Podporované: JPG, PNG, HEIC
- Po uploade: loading spinner
- Po odpovedi: zobrazí tabuľku s extrahovanými dátami
- Tlačidlo "Nahrať ďalšiu"
- Responzívny (mobil — fotka priamo z telefónu)
- Volá `POST /upload` na rovnaký server

---

## .env template
```
# Google
GOOGLE_CREDENTIALS_PATH=credentials.json
GOOGLE_DRIVE_FOLDER_ID=
GOOGLE_SHEET_ID=

# Server
HOST=0.0.0.0
PORT=8000
```

## .gitignore
```
.env
credentials.json
__pycache__/
*.pyc
```

---

## Setup kroky (Miloš pred spustením)

1. **Google Cloud Console** → nový projekt → zapnúť Drive API + Sheets API
2. **Service Account** → vytvoriť → stiahnuť `credentials.json`
3. **Google Sheet** → vytvoriť prázdny → zdieľať so service account emailom (Editor)
4. **Google Drive folder** → vytvoriť `OCR_Receipts` → zdieľať so service account emailom (Editor)
5. **Skopírovať** Sheet ID a Drive Folder ID do `.env`

## Spustenie
```bash
cd ocr-receipt-scanner
pip install -r requirements.txt
python main.py
# → otvor http://localhost:8000 v prehliadači
```

---

## Bezpečnosť
- OCR 100% lokálne — žiadne externé AI API
- Google credentials len v `.env` a `.gitignore`
- Temp súbory sa mažú po spracovaní
- Single user tool — beží na localhost

## Neskôr (keď sa vrátime k WhatsApp)
- Pridať WhatsApp integráciu cez Make.com
- Make webhook → volá tento server na `/upload`
- Zvyšok flow ostane rovnaký

## Čo toto NIE JE
- Žiadne platené API
- Žiadny Make.com (zatiaľ)
- Žiadna databáza (Google Sheets = databáza)
- Žiadny user auth (personal tool)
