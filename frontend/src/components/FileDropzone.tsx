import { useRef, useState } from "react";
import { formatBytes, getFileExtension } from "../utils/format";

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
      className={`dropzone${isDragging ? " dropzone--active" : ""}${
        selectedFile ? " dropzone--filled" : ""
      }${disabled ? " dropzone--disabled" : ""}`}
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
        <div className="dropzone__selected">
          <div className="dropzone__meta">
            <span className="tag tag--mono">{getFileExtension(selectedFile.name).toUpperCase()}</span>
            <div>
              <p className="dropzone__filename">{selectedFile.name}</p>
              <p className="dropzone__submeta">
                {formatBytes(selectedFile.size)} ({selectedFile.size.toLocaleString()} bytes)
                {selectedFile.type ? ` · ${selectedFile.type}` : ""}
              </p>
            </div>
          </div>

          <div className="dropzone__actions">
            <button
              type="button"
              className="btn btn--ghost"
              disabled={disabled}
              onClick={() => inputRef.current?.click()}
            >
              Replace
            </button>
            <button
              type="button"
              className="btn btn--ghost"
              disabled={disabled}
              onClick={() => onSelectFile(null)}
            >
              Clear
            </button>
          </div>
        </div>
      ) : (
        <div className="dropzone__empty">
          <p className="dropzone__title">{label}</p>
          <p className="dropzone__hint">{hint}</p>
          <button
            type="button"
            className="btn btn--secondary"
            disabled={disabled}
            onClick={() => inputRef.current?.click()}
          >
            Select File
          </button>
        </div>
      )}
    </div>
  );
}
