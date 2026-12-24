<img width="1536" height="1024" alt="amongus" src="https://github.com/user-attachments/assets/04ea758a-993a-4508-b6a7-65b435055a16" />


# ABIGUS
Hai!!,
ABIGUS is a file storage utility that lets you hide ordinary files inside formats you wouldn't normally use for storage. It can encode a file into a PNG image or WAV audio file and recover the original with its filename and contents intact.

If you find any issues please mail me or open an issue. 🔥

You can also import a public GitHub repository directly as a ZIP archive, without downloading it yourself first.

**Live app:** [https://abigus.vercel.app](https://abigus.vercel.app)  
**Support:** [alrikkchishi@gmail.com](mailto:alrikkchishi@gmail.com)



## AI Use NOTE
Fine tuning the UI and removing background of images.

## How it works

Before encoding, ABIGUS wraps the original file in a small container. This includes the file's metadata and a SHA-256 checksum, which is used to check the data during recovery.

The container is then encoded into your chosen carrier format. When you upload that carrier for recovery, ABIGUS extracts the container, checks its integrity and returns the original file.

The idea is simple: the carrier changes, but the original file stays intact.

## Supported formats

| Format | Description |
| ------ | ----------- |
| PNG | Stores the container in lossless image pixel data |
| WAV | Stores the container in uncompressed PCM audio samples |

Both formats support lossless recovery.

## GitHub repository import

You can import a public GitHub repository directly into ABIGUS and use its ZIP archive as the input file.

1. Paste the repository's public GitHub URL.
2. ABIGUS fetches its ZIP archive through the GitHub REST API.
3. Choose PNG or WAV as the carrier format.
4. Encode and download the carrier.
5. Upload the carrier whenever you want to recover the original ZIP archive.

**A few things to keep in mind:**

- Only public repositories are supported. Private repositories cannot be imported.
- ABIGUS imports the repository's default branch.
- GitHub's unauthenticated API rate limits apply.
- Repository archives must fit within ABIGUS's configured upload-size limit.

## Running locally (😀if you are into that..)

### Requirements

- Python 3.12+
- Node.js and npm

### 1. Clone the repository

```bash
git clone https://github.com/alrikkk/ABIGUS.git
cd ABIGUS
```

### 2. Start the backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The backend will be available at `http://127.0.0.1:8000`.

### 3. Start the frontend

Open another terminal from the project root:

```bash
cd frontend
npm install
npm run dev
```

The frontend will usually be available at `http://localhost:5173`.

During development, Vite forwards `/api` requests to the local backend.

## Configuration

The backend supports these environment variables:

| Variable | Default | Description |
| -------- | ------- | ----------- |
| `ABIGUS_MAX_ENCODE_BYTES` | 25 MiB | Maximum original file size accepted for encoding |
| `ABIGUS_MAX_DECODE_BYTES` | 40 MiB | Maximum carrier upload size accepted for recovery |
| `ABIGUS_GITHUB_TIMEOUT_SECONDS` | 20 | Timeout for GitHub archive requests |
| `ABIGUS_CORS_ORIGINS` | Localhost origins | Comma-separated list of permitted frontend origins |

For a deployed frontend, set `VITE_API_BASE_URL` to the backend API's base URL before building the frontend.

## API endpoints

| Method | Endpoint | Purpose |
| ------ | -------- | ------- |
| `GET` | `/api/health` | Check whether the backend is running |
| `GET` | `/api/carriers` | List supported carrier formats and size limits |
| `POST` | `/api/encode` | Encode an uploaded file into a carrier |
| `POST` | `/api/decode` | Recover a file from a carrier |
| `POST` | `/api/import/github` | Import a public GitHub repository as a ZIP archive |

Interactive API documentation is available at `/docs` while the backend is running locally.

## Tech stack (what was used)

- **Frontend:** React, TypeScript, Vite
- **Backend:** Python, FastAPI
- **Image processing:** Pillow
- **HTTP client:** HTTPX
- **Testing:** Pytest

## File integrity

ABIGUS uses SHA-256 checksums to detect accidental corruption in the stored container data. This is an integrity check, not encryption or authentication. Files are not encrypted.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

## Support

Found a bug or have a question? Feel free to reach out at [alrikkchishi@gmail.com](mailto:alrikkchishi@gmail.com).


## Preview - 

<img width="1512" height="827" alt="Screenshot 2026-12-05 at 11 45 35 PM" src="https://github.com/user-attachments/assets/3ec25a3f-5e1c-4ba1-abcf-05cf518a78f2" />
