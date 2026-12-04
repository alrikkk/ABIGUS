import { useEffect, useState } from "react";
import {
  decodeFileRequest,
  encodeFileRequest,
  fetchCarriers,
  fetchHealth,
} from "./api/abigus";
import { FileDropzone } from "./components/FileDropzone";
import type {
  CarrierInfo,
  CarrierName,
  DecodeResult,
  EncodeResult,
} from "./types";
import { formatBytes } from "./utils/format";

type WorkspaceMode = "encode" | "decode";

const FALLBACK_CARRIERS: CarrierInfo[] = [
  {
    name: "png",
    display_name: "PNG Image",
    extension: ".png",
    media_type: "image/png",
    description: "Encodes container bytes as raw 24-bit RGB pixels inside a lossless PNG image.",
  },
  {
    name: "wav",
    display_name: "WAV Audio",
    extension: ".wav",
    media_type: "audio/wav",
    description: "Encodes container bytes as 44.1 kHz mono 16-bit uncompressed PCM samples in a WAV file.",
  },
];

export function App() {
  const [mode, setMode] = useState<WorkspaceMode>("encode");

  // Backend status & capabilities
  const [apiStatus, setApiStatus] = useState<"checking" | "online" | "offline">("checking");
  const [containerVersion, setContainerVersion] = useState<number>(1);
  const [carriers, setCarriers] = useState<CarrierInfo[]>(FALLBACK_CARRIERS);
  const [maxEncodeBytes, setMaxEncodeBytes] = useState<number>(25 * 1024 * 1024);
  const [maxDecodeBytes, setMaxDecodeBytes] = useState<number>(40 * 1024 * 1024);

  // Encode state
  const [encodeFile, setEncodeFile] = useState<File | null>(null);
  const [selectedCarrier, setSelectedCarrier] = useState<CarrierName>("png");
  const [encodeLoading, setEncodeLoading] = useState(false);
  const [encodeError, setEncodeError] = useState<string | null>(null);
  const [encodeResult, setEncodeResult] = useState<EncodeResult | null>(null);

  // Decode state
  const [decodeFile, setDecodeFile] = useState<File | null>(null);
  const [decodeCarrierMode, setDecodeCarrierMode] = useState<CarrierName | "auto">("auto");
  const [decodeLoading, setDecodeLoading] = useState(false);
  const [decodeError, setDecodeError] = useState<string | null>(null);
  const [decodeResult, setDecodeResult] = useState<DecodeResult | null>(null);

  useEffect(() => {
    let active = true;

    async function loadCapabilities() {
      try {
        const [health, carrierPayload] = await Promise.all([
          fetchHealth(),
          fetchCarriers(),
        ]);
        if (!active) return;

        setApiStatus(health.status === "ok" ? "online" : "offline");
        setContainerVersion(health.container_version);
        if (carrierPayload.carriers.length > 0) {
          setCarriers(carrierPayload.carriers);
        }
        setMaxEncodeBytes(carrierPayload.max_encode_bytes);
        setMaxDecodeBytes(carrierPayload.max_decode_bytes);
      } catch {
        if (!active) return;
        setApiStatus("offline");
      }
    }

    void loadCapabilities();
    return () => {
      active = false;
    };
  }, []);

  // Revoke object URLs when replaced or unmounted
  useEffect(() => {
    return () => {
      if (encodeResult) {
        URL.revokeObjectURL(encodeResult.blobUrl);
      }
    };
  }, [encodeResult]);

  useEffect(() => {
    return () => {
      if (decodeResult) {
        URL.revokeObjectURL(decodeResult.blobUrl);
      }
    };
  }, [decodeResult]);

  const handleSelectEncodeFile = (file: File | null) => {
    setEncodeResult(null);
    setEncodeError(null);
    setEncodeFile(file);

    if (!file) return;
    if (file.size === 0) {
      setEncodeError("Selected file is empty (0 bytes). Choose a non-empty file.");
    } else if (file.size > maxEncodeBytes) {
      setEncodeError(
        `Selected file (${formatBytes(file.size)}) exceeds the ${formatBytes(maxEncodeBytes)} upload limit.`,
      );
    }
  };

  const handleSelectDecodeFile = (file: File | null) => {
    setDecodeResult(null);
    setDecodeError(null);
    setDecodeFile(file);

    if (!file) return;
    if (file.size === 0) {
      setDecodeError("Selected carrier file is empty (0 bytes).");
    } else if (file.size > maxDecodeBytes) {
      setDecodeError(
        `Selected carrier (${formatBytes(file.size)}) exceeds the ${formatBytes(maxDecodeBytes)} upload limit.`,
      );
    }
  };

  const canEncode =
    Boolean(encodeFile) &&
    encodeFile!.size > 0 &&
    encodeFile!.size <= maxEncodeBytes &&
    !encodeLoading;

  const canDecode =
    Boolean(decodeFile) &&
    decodeFile!.size > 0 &&
    decodeFile!.size <= maxDecodeBytes &&
    !decodeLoading;

  const handleEncodeSubmit = async () => {
    if (!encodeFile || !canEncode) return;

    setEncodeLoading(true);
    setEncodeError(null);
    setEncodeResult(null);

    try {
      const result = await encodeFileRequest(encodeFile, selectedCarrier);
      setEncodeResult(result);
    } catch (error) {
      setEncodeError(error instanceof Error ? error.message : "Encoding failed.");
    } finally {
      setEncodeLoading(false);
    }
  };

  const handleDecodeSubmit = async () => {
    if (!decodeFile || !canDecode) return;

    setDecodeLoading(true);
    setDecodeError(null);
    setDecodeResult(null);

    try {
      const result = await decodeFileRequest(decodeFile, decodeCarrierMode);
      setDecodeResult(result);
    } catch (error) {
      setDecodeError(error instanceof Error ? error.message : "Recovery failed.");
    } finally {
      setDecodeLoading(false);
    }
  };

  const triggerDownload = (blobUrl: string, filename: string) => {
    const link = document.createElement("a");
    link.href = blobUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  const overheadBytes =
    encodeResult ? encodeResult.carrierSize - encodeResult.originalSize : 0;

  return (
    <div className="page">
      <header className="topbar">
        <div className="topbar__inner">
          <div className="brand">
            <span className="brand__name">ABIGUS</span>
            <span className="brand__spec">CONTAINER v{containerVersion} · SHA-256</span>
          </div>

          <div className="status-group">
            <span className={`status-pill status-pill--${apiStatus}`}>
              <span className="status-pill__dot" aria-hidden="true" />
              {apiStatus === "online"
                ? "API ONLINE"
                : apiStatus === "offline"
                  ? "API OFFLINE"
                  : "CONNECTING"}
            </span>
            <span className="limit-label">LIMIT {formatBytes(maxEncodeBytes)}</span>
          </div>
        </div>
      </header>

      <main className="container">
        <section className="intro">
          <h1 className="intro__title">Byte-exact file storage inside unconventional carriers.</h1>
          <p className="intro__subtitle">
            Wrap any file in a checksummed ABIGUS binary container, store it inside a lossless PNG
            image or 16-bit PCM WAV stream, and recover the exact original bytes later.
          </p>
        </section>

        {apiStatus === "offline" && (
          <div className="banner banner--error" role="alert">
            Backend API is unreachable. Start FastAPI on port 8000 before encoding or decoding.
          </div>
        )}

        <div className="mode-tabs" role="tablist" aria-label="ABIGUS workspace mode">
          <button
            type="button"
            role="tab"
            aria-selected={mode === "encode"}
            className={`mode-tab${mode === "encode" ? " mode-tab--active" : ""}`}
            onClick={() => setMode("encode")}
          >
            <span className="mode-tab__index">01</span>
            Encode into Carrier
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "decode"}
            className={`mode-tab${mode === "decode" ? " mode-tab--active" : ""}`}
            onClick={() => setMode("decode")}
          >
            <span className="mode-tab__index">02</span>
            Recover from Carrier
          </button>
        </div>

        {mode === "encode" ? (
          <section className="panel" aria-label="Encode file into carrier">
            <div className="panel__section">
              <div className="section-head">
                <span className="section-head__step">STEP 1</span>
                <h2 className="section-head__title">Source File</h2>
              </div>

              <FileDropzone
                id="encode-file-input"
                label="Drop any file here to store it"
                hint="PDF, ZIP, image, binary, or text. Original filename and bytes are preserved."
                selectedFile={encodeFile}
                disabled={encodeLoading}
                onSelectFile={handleSelectEncodeFile}
              />
            </div>

            <div className="panel__section">
              <div className="section-head">
                <span className="section-head__step">STEP 2</span>
                <h2 className="section-head__title">Target Carrier</h2>
              </div>

              <div className="carrier-grid" role="radiogroup" aria-label="Carrier format">
                {carriers.map((carrier) => {
                  const isSelected = selectedCarrier === carrier.name;
                  return (
                    <button
                      key={carrier.name}
                      type="button"
                      role="radio"
                      aria-checked={isSelected}
                      disabled={encodeLoading}
                      className={`carrier-option${isSelected ? " carrier-option--selected" : ""}`}
                      onClick={() => {
                        setSelectedCarrier(carrier.name);
                        setEncodeResult(null);
                      }}
                    >
                      <div className="carrier-option__header">
                        <span className="carrier-option__title">{carrier.display_name}</span>
                        <span className="tag tag--mono">{carrier.extension}</span>
                      </div>
                      <p className="carrier-option__desc">{carrier.description}</p>
                      <span className="carrier-option__mime">{carrier.media_type}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="panel__actions">
              <button
                type="button"
                className="btn btn--primary"
                disabled={!canEncode}
                onClick={handleEncodeSubmit}
              >
                {encodeLoading
                  ? `Encoding into ${selectedCarrier.toUpperCase()}...`
                  : `Encode to ${selectedCarrier.toUpperCase()}`}
              </button>
            </div>

            {encodeError && (
              <div className="banner banner--error" role="alert">
                {encodeError}
              </div>
            )}

            {encodeResult && (
              <div className="result" aria-live="polite">
                <div className="result__header">
                  <div>
                    <span className="badge badge--success">CARRIER READY</span>
                    <h3 className="result__title">{encodeResult.downloadFilename}</h3>
                  </div>
                  <div className="result__actions">
                    <button
                      type="button"
                      className="btn btn--primary"
                      onClick={() =>
                        triggerDownload(encodeResult.blobUrl, encodeResult.downloadFilename)
                      }
                    >
                      Download {encodeResult.carrier.toUpperCase()}
                    </button>
                    <button
                      type="button"
                      className="btn btn--ghost"
                      onClick={() => handleSelectEncodeFile(null)}
                    >
                      Reset
                    </button>
                  </div>
                </div>

                <dl className="telemetry">
                  <div className="telemetry__item">
                    <dt>Source File</dt>
                    <dd>{encodeResult.originalFilename}</dd>
                  </div>
                  <div className="telemetry__item">
                    <dt>Original Size</dt>
                    <dd>{formatBytes(encodeResult.originalSize)} ({encodeResult.originalSize.toLocaleString()} B)</dd>
                  </div>
                  <div className="telemetry__item">
                    <dt>Carrier Size</dt>
                    <dd>{formatBytes(encodeResult.carrierSize)} ({encodeResult.carrierSize.toLocaleString()} B)</dd>
                  </div>
                  <div className="telemetry__item">
                    <dt>Framing Delta</dt>
                    <dd>
                      {overheadBytes >= 0 ? "+" : ""}
                      {overheadBytes.toLocaleString()} B
                    </dd>
                  </div>
                </dl>

                <div className="preview">
                  <span className="preview__label">Generated Carrier Artifact</span>
                  {encodeResult.carrier === "png" ? (
                    <img
                      src={encodeResult.blobUrl}
                      alt={`ABIGUS PNG carrier for ${encodeResult.originalFilename}`}
                      className="preview__image"
                    />
                  ) : (
                    <audio
                      controls
                      src={encodeResult.blobUrl}
                      className="preview__audio"
                    />
                  )}
                </div>
              </div>
            )}
          </section>
        ) : (
          <section className="panel" aria-label="Recover file from carrier">
            <div className="panel__section">
              <div className="section-head">
                <span className="section-head__step">STEP 1</span>
                <h2 className="section-head__title">Carrier File</h2>
              </div>

              <FileDropzone
                id="decode-file-input"
                label="Drop an ABIGUS PNG or WAV carrier here"
                hint="Carrier signature and SHA-256 container checksum are verified before recovery."
                accept=".png,.wav,image/png,audio/wav"
                selectedFile={decodeFile}
                disabled={decodeLoading}
                onSelectFile={handleSelectDecodeFile}
              />
            </div>

            <div className="panel__section">
              <div className="section-head">
                <span className="section-head__step">STEP 2</span>
                <h2 className="section-head__title">Carrier Inspection</h2>
              </div>

              <div className="decode-modes" role="radiogroup" aria-label="Carrier decoding mode">
                {[
                  { value: "auto" as const, label: "Auto-detect (magic bytes)" },
                  { value: "png" as const, label: "Require PNG" },
                  { value: "wav" as const, label: "Require WAV" },
                ].map((option) => (
                  <button
                    key={option.value}
                    type="button"
                    role="radio"
                    aria-checked={decodeCarrierMode === option.value}
                    disabled={decodeLoading}
                    className={`pill-option${
                      decodeCarrierMode === option.value ? " pill-option--selected" : ""
                    }`}
                    onClick={() => setDecodeCarrierMode(option.value)}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="panel__actions">
              <button
                type="button"
                className="btn btn--primary"
                disabled={!canDecode}
                onClick={handleDecodeSubmit}
              >
                {decodeLoading ? "Verifying SHA-256 & Recovering..." : "Verify & Recover File"}
              </button>
            </div>

            {decodeError && (
              <div className="banner banner--error" role="alert">
                {decodeError}
              </div>
            )}

            {decodeResult && (
              <div className="result" aria-live="polite">
                <div className="result__header">
                  <div>
                    <span className="badge badge--success">SHA-256 VERIFIED</span>
                    <h3 className="result__title">{decodeResult.recoveredFilename}</h3>
                  </div>
                  <div className="result__actions">
                    <button
                      type="button"
                      className="btn btn--primary"
                      onClick={() =>
                        triggerDownload(decodeResult.blobUrl, decodeResult.recoveredFilename)
                      }
                    >
                      Download Original File
                    </button>
                    <button
                      type="button"
                      className="btn btn--ghost"
                      onClick={() => handleSelectDecodeFile(null)}
                    >
                      Reset
                    </button>
                  </div>
                </div>

                <dl className="telemetry">
                  <div className="telemetry__item">
                    <dt>Recovered Filename</dt>
                    <dd>{decodeResult.recoveredFilename}</dd>
                  </div>
                  <div className="telemetry__item">
                    <dt>Recovered Size</dt>
                    <dd>{formatBytes(decodeResult.originalSize)} ({decodeResult.originalSize.toLocaleString()} B)</dd>
                  </div>
                  <div className="telemetry__item">
                    <dt>Format</dt>
                    <dd>{decodeResult.format.toUpperCase()}</dd>
                  </div>
                  <div className="telemetry__item">
                    <dt>Carrier Decoded</dt>
                    <dd>{decodeResult.carrier.toUpperCase()}</dd>
                  </div>
                </dl>
              </div>
            )}
          </section>
        )}

        <footer className="specs">
          <div className="spec-cell">
            <span className="spec-cell__kicker">01 / CONTAINER</span>
            <p className="spec-cell__text">
              9-byte binary header (<code>ABIG</code> + version + metadata length), UTF-8 JSON
              metadata, raw payload, and trailing 32-byte SHA-256 digest.
            </p>
          </div>
          <div className="spec-cell">
            <span className="spec-cell__kicker">02 / PNG ENGINE</span>
            <p className="spec-cell__text">
              8-byte big-endian length prefix packed into a 256 px wide 24-bit RGB lossless pixel
              grid with zero-padded tail bytes stripped on decode.
            </p>
          </div>
          <div className="spec-cell">
            <span className="spec-cell__kicker">03 / WAV ENGINE</span>
            <p className="spec-cell__text">
              8-byte length prefix packed into 44.1 kHz mono 16-bit uncompressed PCM samples with
              strict header validation on decode.
            </p>
          </div>
        </footer>
      </main>
    </div>
  );
}

export default App;
