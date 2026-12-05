import { useRef, useState } from "react";
import { formatBytes, getFileExtension } from "../utils/format";
import { FileDocIcon } from "./Icons";

interface FileDropzoneProps {
  id: string;
  label: string;
  hint: string;
  accept?: string;
  selectedFile: File | null;
  disabled?: boolean;
  onSelectFile: (file: File | null) => void;
}

export function FileDropzone({
  id,
  label,
  hint,
  accept,
  selectedFile,
  disabled = false,
  onSelectFile,
}: FileDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleFiles = (files: FileList | null) => {
    if (disabled || !files || files.length === 0) {
      return;
    }
    onSelectFile(files[0]);
  };

  return (
    <div
      className={`xp-dropzone${isDragging ? " xp-dropzone--active" : ""}${
        selectedFile ? " xp-dropzone--filled" : ""
      }${disabled ? " xp-dropzone--disabled" : ""}`}
      onDragOver={(event) => {
        event.preventDefault();
        if (!disabled) {
          setIsDragging(true);
        }
      }}
      onDragLeave={(event) => {
        event.preventDefault();
        setIsDragging(false);
      }}
      onDrop={(event) => {
        event.preventDefault();
        setIsDragging(false);
        handleFiles(event.dataTransfer.files);
      }}
    >
      <input
        ref={inputRef}
        id={id}
        type="file"
        accept={accept}
        disabled={disabled}
        className="sr-only"
        onChange={(event) => {
          handleFiles(event.target.files);
          event.target.value = "";
        }}
      />

      {selectedFile ? (
        <div className="xp-dropzone__selected">
          <div className="xp-dropzone__meta">
            <FileDocIcon />
            <div className="xp-dropzone__text">
              <div className="xp-dropzone__name-row">
                <p className="xp-dropzone__filename">{selectedFile.name}</p>
                <span className="xp-ext-badge">
                  {getFileExtension(selectedFile.name).toUpperCase()}
                </span>
              </div>
              <p className="xp-dropzone__submeta">
                {formatBytes(selectedFile.size)} ({selectedFile.size.toLocaleString()} bytes)
                {selectedFile.type ? ` · ${selectedFile.type}` : ""}
              </p>
            </div>
          </div>

          <div className="xp-dropzone__actions">
            <button
              type="button"
              className="xp-btn xp-btn--silver"
              disabled={disabled}
              onClick={() => inputRef.current?.click()}
            >
              Replace...
            </button>
            <button
              type="button"
              className="xp-btn xp-btn--silver"
              disabled={disabled}
              onClick={() => onSelectFile(null)}
            >
              Clear
            </button>
          </div>
        </div>
      ) : (
        <div className="xp-dropzone__empty">
          <FileDocIcon />
          <p className="xp-dropzone__title">{label}</p>
          <p className="xp-dropzone__hint">{hint}</p>
          <button
            type="button"
            className="xp-btn xp-btn--aqua"
            disabled={disabled}
            onClick={() => inputRef.current?.click()}
          >
            Browse File...
          </button>
        </div>
      )}
    </div>
  );
}
