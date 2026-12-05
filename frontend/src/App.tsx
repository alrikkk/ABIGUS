import { useEffect, useRef, useState } from "react";
import {
  decodeFileRequest,
  encodeFileRequest,
  fetchCarriers,
  fetchHealth,
  importGithubRepoRequest,
} from "./api/abigus";
import { AmbientAudioControl } from "./components/AmbientAudioControl";
import { FileDropzone } from "./components/FileDropzone";
import { SkyBackdrop } from "./components/SkyBackdrop";
import {
  CheckCircleIcon,
  DownloadIcon,
  ErrorCircleIcon,
  PngImageIcon,
  WavAudioIcon,
} from "./components/Icons";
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
    description: "24-bit RGB lossless pixel grid",
  },
  {
    name: "wav",
    display_name: "WAV Audio",
    extension: ".wav",
    media_type: "audio/wav",
    description: "44.1 kHz mono 16-bit PCM stream",
  },
];

export function App() {
  const [mode, setMode] = useState<WorkspaceMode>("encode");

  // Backend status & capabilities
  const [apiStatus, setApiStatus] = useState<"checking" | "online" | "offline">("checking");
  const [carriers, setCarriers] = useState<CarrierInfo[]>(FALLBACK_CARRIERS);
  const [maxEncodeBytes, setMaxEncodeBytes] = useState<number>(25 * 1024 * 1024);
  const [maxDecodeBytes, setMaxDecodeBytes] = useState<number>(40 * 1024 * 1024);

  // Encode state
  const [encodeFile, setEncodeFile] = useState<File | null>(null);
  const [selectedCarrier, setSelectedCarrier] = useState<CarrierName>("png");
  const [encodeLoading, setEncodeLoading] = useState(false);
  const [encodeError, setEncodeError] = useState<string | null>(null);
  const [encodeResult, setEncodeResult] = useState<EncodeResult | null>(null);

  // GitHub repository import state
  const [githubUrl, setGithubUrl] = useState("");
  const [githubImporting, setGithubImporting] = useState(false);
  const [githubError, setGithubError] = useState<string | null>(null);
  const githubAbortRef = useRef<AbortController | null>(null);
  const isMountedRef = useRef(true);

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

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
      githubAbortRef.current?.abort();
    };
  }, []);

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
    setGithubError(null);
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

  const handleImportGithub = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = githubUrl.trim();
    if (!trimmed || githubImporting || encodeLoading) {
      return;
    }

    const controller = new AbortController();
    githubAbortRef.current = controller;

    setGithubImporting(true);
    setGithubError(null);
    setEncodeError(null);
    setEncodeResult(null);

    try {
      const importedFile = await importGithubRepoRequest(trimmed, controller.signal);
      if (!isMountedRef.current || controller.signal.aborted) {
        return;
      }
      handleSelectEncodeFile(importedFile);
    } catch (error) {
      if (
        !isMountedRef.current ||
        controller.signal.aborted ||
        (error instanceof DOMException && error.name === "AbortError")
      ) {
        return;
      }
      setGithubError(
        error instanceof Error ? error.message : "Failed to import GitHub repository.",
      );
    } finally {
      if (githubAbortRef.current === controller) {
        githubAbortRef.current = null;
      }
      if (isMountedRef.current) {
        setGithubImporting(false);
      }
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
    !encodeLoading &&
    !githubImporting;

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
    <div className="xp-desktop">
      <SkyBackdrop />

      <main className="xp-window" aria-label="ABIGUS File Carrier Utility">
        <header className="xp-titlebar">
          <div className="xp-titlebar__brand">
            <img
              src="/logo.png"
              alt="ABIGUS logo"
              className="xp-titlebar__logo"
            />
            <h1 className="xp-titlebar__title">ABIGUS — Weird Storage Utility</h1>
          </div>

          <AmbientAudioControl />
        </header>

        <div className="xp-body">
          {apiStatus === "offline" && (
            <div className="xp-alert xp-alert--error" role="alert">
              <ErrorCircleIcon />
              <span>
                Backend service is offline. Start FastAPI on port 8000 to encode or recover files.
              </span>
            </div>
          )}

          <div className="xp-tabs" role="tablist" aria-label="ABIGUS mode">
            <button
              type="button"
              role="tab"
              aria-selected={mode === "encode"}
              className={`xp-tab${mode === "encode" ? " xp-tab--active" : ""}`}
              onClick={() => setMode("encode")}
            >
              Encode File
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === "decode"}
              className={`xp-tab${mode === "decode" ? " xp-tab--active" : ""}`}
              onClick={() => setMode("decode")}
            >
              Recover File
            </button>
          </div>

          {mode === "encode" ? (
            <section className="xp-tabpane" aria-label="Encode file into carrier">
              <fieldset className="xp-groupbox">
                <legend className="xp-groupbox__legend">1. Choose a file to hide</legend>
                <FileDropzone
                  id="encode-file-input"
                  label="Drag & drop any file here"
                  hint="PDF, ZIP, image, document, or raw binary. Exact filename and bytes are preserved."
                  selectedFile={encodeFile}
                  disabled={encodeLoading || githubImporting}
                  onSelectFile={handleSelectEncodeFile}
                />

                <form
                  className="xp-github-import"
                  noValidate
                  aria-busy={githubImporting}
                  onSubmit={handleImportGithub}
                >
                  <label className="xp-github-import__label" htmlFor="github-repo-url">
                    Or import a public GitHub repository (.zip)
                  </label>
                  <div className="xp-github-import__row">
                    <input
                      id="github-repo-url"
                      type="url"
                      className="xp-input"
                      placeholder="https://github.com/owner/repository"
                      value={githubUrl}
                      disabled={encodeLoading || githubImporting}
                      onChange={(event) => {
                        setGithubUrl(event.target.value);
                        if (githubError) setGithubError(null);
                      }}
                    />
                    <button
                      type="submit"
                      className="xp-btn xp-btn--aqua"
                      disabled={!githubUrl.trim() || encodeLoading || githubImporting}
                    >
                      {githubImporting ? "Importing..." : "Import ZIP"}
                    </button>
                  </div>
                  {githubImporting && (
                    <div className="xp-github-import__status" role="status" aria-live="polite">
                      <div className="xp-progress" aria-hidden="true">
                        <div className="xp-progress__bar" />
                      </div>
                      <span>Downloading repository ZIP from GitHub...</span>
                    </div>
                  )}
                  {githubError && (
                    <div className="xp-alert xp-alert--error" role="alert">
                      <ErrorCircleIcon />
                      <span>{githubError}</span>
                    </div>
                  )}
                </form>
              </fieldset>

              <fieldset className="xp-groupbox">
                <legend className="xp-groupbox__legend">2. Choose a carrier format</legend>
                <div className="xp-carrier-grid" role="radiogroup" aria-label="Carrier format">
                  {carriers.map((carrier) => {
                    const isSelected = selectedCarrier === carrier.name;
                    return (
                      <button
                        key={carrier.name}
                        type="button"
                        role="radio"
                        aria-checked={isSelected}
                        disabled={encodeLoading || githubImporting}
                        className={`xp-carrier-card${
                          isSelected ? " xp-carrier-card--selected" : ""
                        }`}
                        onClick={() => {
                          setSelectedCarrier(carrier.name);
                          setEncodeResult(null);
                        }}
                      >
                        <div className="xp-carrier-card__icon">
                          {carrier.name === "png" ? <PngImageIcon /> : <WavAudioIcon />}
                        </div>
                        <div className="xp-carrier-card__top">
                          <span className="xp-carrier-card__name">{carrier.display_name}</span>
                          <span className="xp-ext-badge">{carrier.extension}</span>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </fieldset>

              <div className="xp-action-row">
                <button
                  type="button"
                  className="xp-btn xp-btn--green"
                  disabled={!canEncode}
                  onClick={handleEncodeSubmit}
                >
                  {encodeLoading
                    ? `Encoding to ${selectedCarrier.toUpperCase()}...`
                    : `Encode to ${selectedCarrier.toUpperCase()}`}
                </button>

                {encodeLoading && (
                  <div className="xp-progress" role="status" aria-label="Encoding in progress">
                    <div className="xp-progress__bar" />
                  </div>
                )}
              </div>

              {encodeError && (
                <div className="xp-alert xp-alert--error" role="alert">
                  <ErrorCircleIcon />
                  <span>{encodeError}</span>
                </div>
              )}

              {encodeResult && (
                <div className="xp-result" aria-live="polite">
                  <div className="xp-result__header">
                    <div className="xp-result__title-wrap">
                      <CheckCircleIcon />
                      <div>
                        <span className="xp-result__kicker">Carrier Generated</span>
                        <h2 className="xp-result__title">{encodeResult.downloadFilename}</h2>
                      </div>
                    </div>

                    <div className="xp-result__actions">
                      <button
                        type="button"
                        className="xp-btn xp-btn--green"
                        onClick={() =>
                          triggerDownload(encodeResult.blobUrl, encodeResult.downloadFilename)
                        }
                      >
                        <DownloadIcon />
                        Download {encodeResult.carrier.toUpperCase()}
                      </button>
                      <button
                        type="button"
                        className="xp-btn xp-btn--silver"
                        onClick={() => handleSelectEncodeFile(null)}
                      >
                        New File
                      </button>
                    </div>
                  </div>

                  <dl className="xp-details">
                    <div>
                      <dt>Source File</dt>
                      <dd>{encodeResult.originalFilename}</dd>
                    </div>
                    <div>
                      <dt>Original Size</dt>
                      <dd>
                        {formatBytes(encodeResult.originalSize)} (
                        {encodeResult.originalSize.toLocaleString()} B)
                      </dd>
                    </div>
                    <div>
                      <dt>Carrier Size</dt>
                      <dd>
                        {formatBytes(encodeResult.carrierSize)} (
                        {encodeResult.carrierSize.toLocaleString()} B)
                      </dd>
                    </div>
                    <div>
                      <dt>Container Delta</dt>
                      <dd>
                        {overheadBytes >= 0 ? "+" : ""}
                        {overheadBytes.toLocaleString()} B
                      </dd>
                    </div>
                  </dl>

                  <div className="xp-preview">
                    <span className="xp-preview__label">Carrier Preview</span>
                    {encodeResult.carrier === "png" ? (
                      <img
                        src={encodeResult.blobUrl}
                        alt={`ABIGUS PNG carrier for ${encodeResult.originalFilename}`}
                        className="xp-preview__image"
                      />
                    ) : (
                      <audio
                        controls
                        src={encodeResult.blobUrl}
                        className="xp-preview__audio"
                      />
                    )}
                  </div>
                </div>
              )}
            </section>
          ) : (
            <section className="xp-tabpane" aria-label="Recover file from carrier">
              <fieldset className="xp-groupbox">
                <legend className="xp-groupbox__legend">1. Choose an ABIGUS carrier file</legend>
                <FileDropzone
                  id="decode-file-input"
                  label="Drag & drop a .png or .wav carrier here"
                  hint="Carrier format and SHA-256 integrity checksum are verified before download."
                  accept=".png,.wav,image/png,audio/wav"
                  selectedFile={decodeFile}
                  disabled={decodeLoading}
                  onSelectFile={handleSelectDecodeFile}
                />
              </fieldset>

              <fieldset className="xp-groupbox">
                <legend className="xp-groupbox__legend">2. Carrier detection mode</legend>
                <div className="xp-radio-row" role="radiogroup" aria-label="Carrier decoding mode">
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
                      className={`xp-mode-pill${
                        decodeCarrierMode === option.value ? " xp-mode-pill--selected" : ""
                      }`}
                      onClick={() => setDecodeCarrierMode(option.value)}
                    >
                      <span className="xp-mode-pill__dot" aria-hidden="true" />
                      {option.label}
                    </button>
                  ))}
                </div>
              </fieldset>

              <div className="xp-action-row">
                <button
                  type="button"
                  className="xp-btn xp-btn--green"
                  disabled={!canDecode}
                  onClick={handleDecodeSubmit}
                >
                  {decodeLoading ? "Verifying & Recovering..." : "Verify & Recover File"}
                </button>

                {decodeLoading && (
                  <div className="xp-progress" role="status" aria-label="Recovery in progress">
                    <div className="xp-progress__bar" />
                  </div>
                )}
              </div>

              {decodeError && (
                <div className="xp-alert xp-alert--error" role="alert">
                  <ErrorCircleIcon />
                  <span>{decodeError}</span>
                </div>
              )}

              {decodeResult && (
                <div className="xp-result" aria-live="polite">
                  <div className="xp-result__header">
                    <div className="xp-result__title-wrap">
                      <CheckCircleIcon />
                      <div>
                        <span className="xp-result__kicker">SHA-256 Verified</span>
                        <h2 className="xp-result__title">{decodeResult.recoveredFilename}</h2>
                      </div>
                    </div>

                    <div className="xp-result__actions">
                      <button
                        type="button"
                        className="xp-btn xp-btn--green"
                        onClick={() =>
                          triggerDownload(decodeResult.blobUrl, decodeResult.recoveredFilename)
                        }
                      >
                        <DownloadIcon />
                        Download Original File
                      </button>
                      <button
                        type="button"
                        className="xp-btn xp-btn--silver"
                        onClick={() => handleSelectDecodeFile(null)}
                      >
                        New Carrier
                      </button>
                    </div>
                  </div>

                  <dl className="xp-details">
                    <div>
                      <dt>Recovered Filename</dt>
                      <dd>{decodeResult.recoveredFilename}</dd>
                    </div>
                    <div>
                      <dt>Recovered Size</dt>
                      <dd>
                        {formatBytes(decodeResult.originalSize)} (
                        {decodeResult.originalSize.toLocaleString()} B)
                      </dd>
                    </div>
                    <div>
                      <dt>Original Format</dt>
                      <dd>{decodeResult.format.toUpperCase()}</dd>
                    </div>
                    <div>
                      <dt>Carrier Decoded</dt>
                      <dd>{decodeResult.carrier.toUpperCase()}</dd>
                    </div>
                  </dl>
                </div>
              )}
            </section>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
