# ABIGUS

ABIGUS is an experimental file-storage platform ("Weird Storage") that embeds arbitrary files—PDFs, ZIP archives, images, documents, or raw binary data—inside unconventional carrier formats and recovers the original files **byte-for-byte**.

Currently supported carriers:
- **PNG** (`image/png`): Lossless 24-bit RGB image (`256` px wide pixel grid)
- **WAV** (`audio/wav`): Uncompressed `44,100 Hz`, mono, `16-bit` PCM audio

---

## How It Works

Every stored file is wrapped in a common binary **ABIGUS container** before being encoded into a carrier:

```text
+-------------------+-------------------+-------------------+---------------------+
| Header (9 bytes)  | Metadata (UTF-8)  | Payload (N bytes) | SHA-256 (32 bytes)  |
| >4sBI:            | JSON: filename,   | Original file     | Digest over header  |
| b"ABIG", v1, len  | size, format, ver | bytes verbatim    | + metadata + payload|
+-------------------+-------------------+-------------------+---------------------+
```

1. **Encode:** The original file is packaged with its validated basename, byte size, format, and container version, then hashed with SHA-256. The selected carrier engine prefixes an 8-byte big-endian container length (`>Q`), pads only to satisfy pixel/sample alignment, and emits a valid `.png` or `.wav` file.
2. **Decode:** The carrier engine validates the PNG or WAV structure, extracts the exact container length (stripping alignment padding), verifies the SHA-256 digest and metadata before returning or writing any bytes, and restores the original file verbatim.

---

## Architecture Overview

```text
ABIGUS/
├── backend/
│   ├── app/
│   │   ├── api/routes.py             # FastAPI REST endpoints (/api/*)
│   │   ├── core/
│   │   │   ├── config.py             # Upload size limits & CORS settings
│   │   │   ├── container_format.py   # Binary container pack/parse & validation
│   │   │   └── file_storage.py       # Byte & disk storage/recovery helpers
│   │   ├── engines/
│   │   │   ├── png_engine.py         # Lossless RGB PNG carrier codec
│   │   │   ├── wav_engine.py         # 16-bit mono 44.1 kHz PCM WAV codec
│   │   │   └── registry.py           # Extensible carrier registry & magic detection
│   │   └── main.py                   # FastAPI app entrypoint
│   ├── tests/                        # Pytest unit & API integration tests
│   ├── pytest.ini
│   └── requirements.txt
└── frontend/                         # React + TypeScript + Vite web interface
```

---

## Getting Started

### Prerequisites
- Python `3.12+`
- Node.js `20+` and `npm`

### 1. Backend Setup & Run

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

uvicorn app.main:app --reload --port 8000
```

API endpoints:
- `GET /api/health` — service status and container version
- `GET /api/carriers` — supported carriers and upload byte limits
- `POST /api/encode` — multipart `file` + `carrier` (`png` or `wav`) -> downloadable carrier
- `POST /api/decode` — multipart `file` (+ optional `carrier`) -> verified original file

### 2. Frontend Setup & Run

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. In development, Vite proxies `/api/*` requests to `http://127.0.0.1:8000`. To target another backend URL, set `VITE_API_BASE_URL`.

---

## Running Tests & Checks

### Backend (Pytest)

```bash
cd backend
source .venv/bin/activate
python -m pytest -v
```

### Frontend (TypeScript, Lint, Production Build)

```bash
cd frontend
npm run lint
npm run build
```

---

## Example API Workflow (`curl`)

```bash
# Encode a PDF into a PNG carrier
curl -X POST http://127.0.0.1:8000/api/encode \
  -F "carrier=png" \
  -F "file=@backend/tests/fixtures/sample.pdf" \
  -o sample_carrier.png

# Recover the original PDF (carrier format auto-detected from magic bytes)
curl -X POST http://127.0.0.1:8000/api/decode \
  -F "file=@sample_carrier.png" \
  -o recovered_sample.pdf
```

---

## Known Limitations

- **No encryption:** SHA-256 detects accidental corruption and non-malicious truncation, not adversarial tampering (anyone with access to the container format could modify data and recompute the SHA-256 digest). Do not treat ABIGUS carriers as encrypted storage.
- **In-memory processing:** Requests and file helpers buffer payloads in memory with configurable size caps (default `25 MiB` encode / `40 MiB` decode via `ABIGUS_MAX_ENCODE_BYTES` and `ABIGUS_MAX_DECODE_BYTES`).
- **Carrier size & strictness:** Carriers are uncompressed/lossless representations; PNG and WAV outputs are slightly larger than the source payload. Transcoding a carrier (e.g., converting PNG to JPEG or WAV to MP3) destroys the stored container.
- **WAV parameter requirements:** The WAV decoder strictly accepts `44,100 Hz`, mono, `16-bit` uncompressed PCM WAV streams generated in ABIGUS's format.

---

## Future Carrier Ideas

The carrier registry (`backend/app/engines/registry.py`) is structured so new formats can be registered without rewriting the storage layer or API. Potential future carriers include:
- CSV / spreadsheet tables
- Minecraft world / region data
- DNS-compatible record representations
