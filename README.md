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



## Tech stack (what was used)

- **Frontend:** React, TypeScript, Vite
- **Backend:** Python, FastAPI
- **Image processing:** Pillow
- **HTTP client:** HTTPX
- **Testing:** Pytest


## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

## Support

Found a bug or have a question? Feel free to reach out at [alrikkchishi@gmail.com](mailto:alrikkchishi@gmail.com).


## Preview - 

<img width="1512" height="827" alt="Screenshot 2026-12-05 at 11 45 35 PM" src="https://github.com/user-attachments/assets/3ec25a3f-5e1c-4ba1-abcf-05cf518a78f2" />
