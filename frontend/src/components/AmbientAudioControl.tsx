import { useEffect, useRef, useState } from "react";
import { SoundIcon } from "./Icons";

const STORAGE_KEY = "abigus.ambientAudio";
const AUDIO_PATH = "/ambient.mp3";
const DEFAULT_VOLUME = 0.25;

function readSavedPreference(): boolean {
  try {
    return window.localStorage.getItem(STORAGE_KEY) === "on";
  } catch {
    return false;
  }
}

function savePreference(enabled: boolean): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, enabled ? "on" : "off");
  } catch {
    // Ignore storage errors in restricted browsing modes.
  }
}

export function AmbientAudioControl() {
  const audioRef = useRef<HTMLAudioElement | null>(null);

  // Audio always starts OFF on load; never attempt autoplay.
  const [isPlaying, setIsPlaying] = useState(false);
  const [savedPreference, setSavedPreference] = useState<boolean>(() => readSavedPreference());
  const [audioAvailable, setAudioAvailable] = useState<boolean>(true);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    async function checkAudioAvailability() {
      try {
        const response = await fetch(AUDIO_PATH, {
          method: "HEAD",
          signal: controller.signal,
        });
        const contentType = (response.headers.get("content-type") ?? "").toLowerCase();
        if (!response.ok || contentType.includes("text/html")) {
          setAudioAvailable(false);
          setStatusMessage("Ambient audio file (/ambient.mp3) has not been added yet.");
        }
      } catch (error) {
        if (error instanceof DOMException && error.name === "AbortError") {
          return;
        }
        setAudioAvailable(false);
        setStatusMessage("Ambient audio file (/ambient.mp3) is unavailable.");
      }
    }

    void checkAudioAvailability();
    return () => {
      controller.abort();
    };
  }, []);

  useEffect(() => {
    const audio = audioRef.current;
    return () => {
      if (audio) {
        audio.pause();
      }
    };
  }, []);

  const handleToggle = async () => {
    const audio = audioRef.current;
    if (!audio || !audioAvailable) {
      return;
    }

    if (isPlaying) {
      audio.pause();
      setIsPlaying(false);
      setSavedPreference(false);
      savePreference(false);
      setStatusMessage(null);
      return;
    }

    try {
      audio.volume = DEFAULT_VOLUME;
      await audio.play();
      setIsPlaying(true);
      setSavedPreference(true);
      savePreference(true);
      setStatusMessage(null);
    } catch {
      setIsPlaying(false);
      setStatusMessage("Could not play ambient audio.");
    }
  };

  const label = !audioAvailable
    ? "Sound: N/A"
    : isPlaying
      ? "Sound: On"
      : "Sound: Off";

  const titleText = !audioAvailable
    ? statusMessage ?? "Ambient audio file (/ambient.mp3) has not been added yet."
    : isPlaying
      ? "Pause ambient background audio"
      : statusMessage
        ? `${statusMessage} Click to retry.`
        : savedPreference
          ? "Play ambient background audio (previous preference: on; click to start)"
          : "Play ambient background audio";

  return (
    <div className="xp-audio-control">
      <audio
        ref={audioRef}
        src={AUDIO_PATH}
        loop
        preload="none"
        onPause={() => setIsPlaying(false)}
        onEnded={() => setIsPlaying(false)}
        onError={() => {
          setAudioAvailable(false);
          setIsPlaying(false);
          setStatusMessage("Ambient audio file (/ambient.mp3) could not be loaded.");
        }}
      />

      <button
        type="button"
        className={`xp-audio-btn${isPlaying ? " xp-audio-btn--active" : ""}`}
        aria-pressed={isPlaying}
        aria-label={titleText}
        title={titleText}
        disabled={!audioAvailable}
        onClick={() => {
          void handleToggle();
        }}
      >
        <SoundIcon active={isPlaying} />
        <span>{label}</span>
      </button>

      <span className="sr-only" role="status" aria-live="polite">
        {statusMessage ?? ""}
      </span>
    </div>
  );
}
