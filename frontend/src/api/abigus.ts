import type {
  CarrierName,
  CarriersResponse,
  DecodeResult,
  EncodeResult,
  HealthResponse,
} from "../types";

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ?? "";

async function extractErrorMessage(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as { detail?: string };
    if (typeof data.detail === "string" && data.detail.trim()) {
      return data.detail;
    }
  } catch {
    // Response was not JSON; fall through to status text.
  }
  return `Request failed (${response.status} ${response.statusText || "Error"})`;
}

function decodeHeaderFilename(rawHeader: string | null, fallback: string): string {
  if (!rawHeader) {
    return fallback;
  }
  try {
    return decodeURIComponent(rawHeader);
  } catch {
    return rawHeader;
  }
}

function hasControlChars(value: string): boolean {
  for (let i = 0; i < value.length; i += 1) {
    const code = value.charCodeAt(i);
    if (code < 32 || (code >= 0x7f && code <= 0x9f)) {
      return true;
    }
  }
  return false;
}

function sanitizeHeaderFilename(rawHeader: string | null, fallback: string): string {
  const decoded = decodeHeaderFilename(rawHeader, fallback).trim();
  if (
    !decoded ||
    decoded === "." ||
    decoded === ".." ||
    decoded.includes("/") ||
    decoded.includes("\\") ||
    hasControlChars(decoded) ||
    /^[A-Za-z]:/.test(decoded)
  ) {
    return fallback;
  }
  return decoded;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE}/api/health`);
  if (!response.ok) {
    throw new Error(await extractErrorMessage(response));
  }
  return (await response.json()) as HealthResponse;
}

export async function fetchCarriers(): Promise<CarriersResponse> {
  const response = await fetch(`${API_BASE}/api/carriers`);
  if (!response.ok) {
    throw new Error(await extractErrorMessage(response));
  }
  return (await response.json()) as CarriersResponse;
}

export async function encodeFileRequest(file: File, carrier: CarrierName): Promise<EncodeResult> {
  const formData = new FormData();
  formData.append("file", file, file.name);
  formData.append("carrier", carrier);

  const response = await fetch(`${API_BASE}/api/encode`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(await extractErrorMessage(response));
  }

  const blob = await response.blob();
  const blobUrl = URL.createObjectURL(blob);

  const downloadFilename = decodeHeaderFilename(
    response.headers.get("X-Abigus-Filename"),
    `output.${carrier}`,
  );
  const originalFilename = decodeHeaderFilename(
    response.headers.get("X-Abigus-Original-Filename"),
    file.name,
  );
  const originalSizeHeader = Number(response.headers.get("X-Abigus-Original-Size"));
  const carrierSizeHeader = Number(response.headers.get("X-Abigus-Carrier-Size"));

  return {
    blobUrl,
    carrier,
    downloadFilename,
    originalFilename,
    originalSize: Number.isFinite(originalSizeHeader) && originalSizeHeader > 0
      ? originalSizeHeader
      : file.size,
    carrierSize: Number.isFinite(carrierSizeHeader) && carrierSizeHeader > 0
      ? carrierSizeHeader
      : blob.size,
    mediaType: response.headers.get("Content-Type") ?? (carrier === "png" ? "image/png" : "audio/wav"),
  };
}

export async function decodeFileRequest(
  file: File,
  carrier: CarrierName | "auto",
): Promise<DecodeResult> {
  const formData = new FormData();
  formData.append("file", file, file.name);
  if (carrier !== "auto") {
    formData.append("carrier", carrier);
  }

  const response = await fetch(`${API_BASE}/api/decode`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(await extractErrorMessage(response));
  }

  const blob = await response.blob();
  const blobUrl = URL.createObjectURL(blob);

  const recoveredFilename = decodeHeaderFilename(
    response.headers.get("X-Abigus-Filename"),
    "recovered.bin",
  );
  const originalSizeHeader = Number(response.headers.get("X-Abigus-Original-Size"));

  return {
    blobUrl,
    carrier: response.headers.get("X-Abigus-Carrier") ?? (carrier === "auto" ? "detected" : carrier),
    recoveredFilename,
    originalSize: Number.isFinite(originalSizeHeader) && originalSizeHeader >= 0
      ? originalSizeHeader
      : blob.size,
    format: response.headers.get("X-Abigus-Format") ?? "bin",
    integrity: response.headers.get("X-Abigus-Integrity") ?? "sha256-verified",
  };
}

export async function importGithubRepoRequest(
  repoUrl: string,
  signal?: AbortSignal,
): Promise<File> {
  const response = await fetch(`${API_BASE}/api/import/github`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ url: repoUrl }),
    signal,
  });

  if (!response.ok) {
    throw new Error(await extractErrorMessage(response));
  }

  const blob = await response.blob();
  const filename = sanitizeHeaderFilename(
    response.headers.get("X-Abigus-Filename"),
    "repository.zip",
  );
  return new File([blob], filename, { type: "application/zip" });
}
