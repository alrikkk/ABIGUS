# Security Policy

## Scope & Threat Model

ABIGUS is an experimental carrier-encoding storage tool, **not** an encryption or authentication system.

- **Integrity verification:** Containers include a SHA-256 digest over the header, metadata, and payload. `parse_container()` verifies this digest before returning recovered bytes or writing to disk.
- **No confidentiality or authenticity:** Payloads and JSON metadata are stored unencrypted, and SHA-256 is an unkeyed integrity check. An attacker who can modify a carrier can also recompute a valid SHA-256 digest. Do not rely on ABIGUS alone to protect confidential data or defend against untrusted, adversarial inputs without external encryption/signing.

## Implemented Safeguards

- **Path traversal & filename validation:** `validate_filename()` rejects empty/whitespace names, `.` and `..`, `/` and `\` separators, Windows drive prefixes, and ASCII control characters (`\x00`–`\x1f`, `\x7f`–`\x9f`).
- **Safe disk recovery:** `recover_file()` verifies destination paths resolve inside the target output directory and opens files with exclusive creation (`xb`) by default so existing files are never silently overwritten.
- **HTTP upload & header protections:**
  - `/api/encode` and `/api/decode` stream uploads in chunks and enforce configurable maximum byte limits (`ABIGUS_MAX_ENCODE_BYTES`, `ABIGUS_MAX_DECODE_BYTES`), returning `413` before buffering oversized payloads.
  - `/api/decode` inspects magic bytes independently of uploaded filenames or MIME types.
  - `Content-Disposition` headers escape/sanitize filenames and use RFC 5987 UTF-8 encoding.
  - Unhandled exceptions return generic `500` responses without stack traces or internal filesystem paths.

## Reporting a Vulnerability

If you discover a security issue in ABIGUS, please avoid disclosing exploit details publicly until a fix is available. Open a private report with the repository maintainer (`alrikkk`) including reproduction steps and affected versions/files.
