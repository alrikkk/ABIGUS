export function FileDocIcon() {
  return (
    <svg width="28" height="28" viewBox="0 0 32 32" aria-hidden="true">
      <path
        d="M7 4h12l6 6v18H7z"
        fill="#ffffff"
        stroke="#6395c9"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <path d="M19 4v6h6" fill="#d7ecff" stroke="#6395c9" strokeWidth="1.5" strokeLinejoin="round" />
      <rect x="10.5" y="14" width="11" height="2" rx="1" fill="#88b8e6" />
      <rect x="10.5" y="18.5" width="11" height="2" rx="1" fill="#88b8e6" />
      <rect x="10.5" y="23" width="7" height="2" rx="1" fill="#6cc070" />
    </svg>
  );
}

export function PngImageIcon() {
  return (
    <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">
      <rect x="2.5" y="3.5" width="19" height="17" rx="2.5" fill="#eaf6ff" stroke="#3c8ad6" strokeWidth="1.4" />
      <circle cx="8" cy="9" r="2" fill="#ffd24c" />
      <path d="M4 17.5l4.8-5.2 3.5 3.6 3.2-4.2 4.5 5.8z" fill="#4db868" />
    </svg>
  );
}

export function WavAudioIcon() {
  return (
    <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">
      <path
        d="M4 9.5h4l5-4v13l-5-4H4z"
        fill="#53b3f7"
        stroke="#1b67b2"
        strokeWidth="1.3"
        strokeLinejoin="round"
      />
      <path d="M16 8.5a4.5 4.5 0 0 1 0 7" fill="none" stroke="#2c974b" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M18.6 6a8 8 0 0 1 0 12" fill="none" stroke="#3aa7d8" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}

export function CheckCircleIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true">
      <defs>
        <linearGradient id="xpGreen" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#85e86a" />
          <stop offset="100%" stopColor="#2f9e34" />
        </linearGradient>
      </defs>
      <circle cx="10" cy="10" r="8.5" fill="url(#xpGreen)" stroke="#237a27" strokeWidth="1" />
      <path d="M6 10.3l2.6 2.6 5.4-5.6" fill="none" stroke="#ffffff" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function ErrorCircleIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true">
      <circle cx="10" cy="10" r="8.5" fill="#e65045" stroke="#a8261d" strokeWidth="1" />
      <path d="M7 7l6 6M13 7l-6 6" fill="none" stroke="#ffffff" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}

export function DownloadIcon() {
  return (
    <svg width="15" height="15" viewBox="0 0 16 16" aria-hidden="true">
      <path d="M8 2v7.5m0 0L5 6.5m3 3l3-3" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M3 12.5h10" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

export function SoundIcon({ active }: { active: boolean }) {
  return (
    <svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true">
      <path
        d="M2.5 6h2.7L8.8 3.2v9.6L5.2 10H2.5z"
        fill="currentColor"
        fillOpacity={active ? 0.95 : 0.75}
      />
      {active ? (
        <>
          <path
            d="M11 5.6a3.2 3.2 0 0 1 0 4.8"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
          <path
            d="M13 3.9a5.6 5.6 0 0 1 0 8.2"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
        </>
      ) : (
        <path
          d="M11 6l3 4m0-4l-3 4"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
        />
      )}
    </svg>
  );
}
