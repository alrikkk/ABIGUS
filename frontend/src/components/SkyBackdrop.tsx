import { useEffect, useRef, useState } from "react";

interface CloudConfig {
  id: "left" | "right" | "accent";
  className: string;
  label: string;
  variant: "wide" | "tall" | "small";
}

interface DropSpec {
  left: string;
  delay: string;
  duration: string;
  height: number;
}

interface BubbleConfig {
  id: string;
  size: number;
  className: string;
}

const CLOUDS: CloudConfig[] = [
  {
    id: "left",
    className: "xp-cloud-btn xp-cloud-btn--left",
    label: "Left cumulus cloud — click for gentle rain",
    variant: "wide",
  },
  {
    id: "right",
    className: "xp-cloud-btn xp-cloud-btn--right",
    label: "Right cumulus cloud — click for gentle rain",
    variant: "tall",
  },
  {
    id: "accent",
    className: "xp-cloud-btn xp-cloud-btn--accent",
    label: "Distant cumulus cloud — click for gentle rain",
    variant: "small",
  },
];

const RAINDROPS: DropSpec[] = [
  { left: "14%", delay: "0s", duration: "1.15s", height: 12 },
  { left: "21%", delay: "0.28s", duration: "1.35s", height: 15 },
  { left: "28%", delay: "0.12s", duration: "1.2s", height: 11 },
  { left: "36%", delay: "0.45s", duration: "1.4s", height: 14 },
  { left: "43%", delay: "0.08s", duration: "1.18s", height: 13 },
  { left: "51%", delay: "0.34s", duration: "1.3s", height: 16 },
  { left: "58%", delay: "0.18s", duration: "1.25s", height: 12 },
  { left: "66%", delay: "0.52s", duration: "1.42s", height: 14 },
  { left: "73%", delay: "0.22s", duration: "1.22s", height: 11 },
  { left: "80%", delay: "0.4s", duration: "1.32s", height: 15 },
  { left: "86%", delay: "0.15s", duration: "1.28s", height: 12 },
];

const BUBBLES: BubbleConfig[] = [
  { id: "b1", size: 52, className: "xp-bubble xp-bubble--1" },
  { id: "b2", size: 28, className: "xp-bubble xp-bubble--2" },
  { id: "b3", size: 40, className: "xp-bubble xp-bubble--3" },
  { id: "b4", size: 22, className: "xp-bubble xp-bubble--4" },
  { id: "b5", size: 46, className: "xp-bubble xp-bubble--5" },
  { id: "b6", size: 32, className: "xp-bubble xp-bubble--6" },
];

const RAIN_DURATION_MS = 3600;

function CumulusCloudSvg({ id, variant }: { id: string; variant: CloudConfig["variant"] }) {
  const gradId = `cloud-body-${id}`;
  const shadeId = `cloud-shade-${id}`;
  const highlightId = `cloud-hi-${id}`;
  const blurId = `cloud-soft-${id}`;

  if (variant === "tall") {
    return (
      <svg viewBox="0 0 240 130" className="xp-cloud-svg" aria-hidden="true">
        <defs>
          <linearGradient id={gradId} x1="0.2" y1="0" x2="0.5" y2="1">
            <stop offset="0%" stopColor="#ffffff" stopOpacity="0.98" />
            <stop offset="68%" stopColor="#f3f8fe" stopOpacity="0.94" />
            <stop offset="100%" stopColor="#cde1f4" stopOpacity="0.88" />
          </linearGradient>
          <linearGradient id={shadeId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#d9eaf8" stopOpacity="0" />
            <stop offset="100%" stopColor="#9ec2e6" stopOpacity="0.45" />
          </linearGradient>
          <radialGradient id={highlightId} cx="38%" cy="28%" r="48%">
            <stop offset="0%" stopColor="#ffffff" stopOpacity="0.95" />
            <stop offset="100%" stopColor="#ffffff" stopOpacity="0" />
          </radialGradient>
          <filter id={blurId} x="-10%" y="-10%" width="120%" height="120%">
            <feGaussianBlur stdDeviation="1.8" />
          </filter>
        </defs>

        <path
          d="M44 102c-17 0-30-11-30-25 0-12 9-22 22-24 4-19 20-32 40-32 10 0 20 4 27 10 7-13 21-21 37-21 23 0 41 17 42 39 14 2 25 13 25 27 0 15-13 26-29 26H44z"
          fill="#b8d5f0"
          fillOpacity="0.28"
          transform="translate(0, 4)"
          filter={`url(#${blurId})`}
        />
        <path
          d="M44 100c-17 0-30-11-30-25 0-12 9-22 22-24 4-19 20-32 40-32 10 0 20 4 27 10 7-13 21-21 37-21 23 0 41 17 42 39 14 2 25 13 25 27 0 15-13 26-29 26H44z"
          fill={`url(#${gradId})`}
        />
        <ellipse cx="118" cy="87" rx="80" ry="13" fill={`url(#${shadeId})`} filter={`url(#${blurId})`} />
        <circle cx="76" cy="52" r="28" fill={`url(#${highlightId})`} />
        <circle cx="140" cy="44" r="34" fill={`url(#${highlightId})`} />
        <circle cx="176" cy="70" r="22" fill={`url(#${highlightId})`} />
      </svg>
    );
  }

  if (variant === "small") {
    return (
      <svg viewBox="0 0 220 120" className="xp-cloud-svg" aria-hidden="true">
        <defs>
          <linearGradient id={gradId} x1="0.2" y1="0" x2="0.4" y2="1">
            <stop offset="0%" stopColor="#ffffff" stopOpacity="0.95" />
            <stop offset="65%" stopColor="#eff7fe" stopOpacity="0.88" />
            <stop offset="100%" stopColor="#c7ddf2" stopOpacity="0.82" />
          </linearGradient>
          <linearGradient id={shadeId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#d9eaf8" stopOpacity="0" />
            <stop offset="100%" stopColor="#9ec2e6" stopOpacity="0.42" />
          </linearGradient>
          <radialGradient id={highlightId} cx="35%" cy="25%" r="52%">
            <stop offset="0%" stopColor="#ffffff" stopOpacity="0.9" />
            <stop offset="100%" stopColor="#ffffff" stopOpacity="0" />
          </radialGradient>
          <filter id={blurId} x="-10%" y="-10%" width="120%" height="120%">
            <feGaussianBlur stdDeviation="1.6" />
          </filter>
        </defs>

        <path
          d="M42 94c-15 0-27-10-27-22 0-11 9-20 20-22 5-16 20-28 38-28 14 0 27 7 34 18 6-6 14-9 23-9 18 0 32 13 33 30 12 2 22 11 22 23 0 11-11 20-24 20H42z"
          fill="#b8d5f0"
          fillOpacity="0.24"
          transform="translate(0, 4)"
          filter={`url(#${blurId})`}
        />
        <path
          d="M42 92c-15 0-27-10-27-22 0-11 9-20 20-22 5-16 20-28 38-28 14 0 27 7 34 18 6-6 14-9 23-9 18 0 32 13 33 30 12 2 22 11 22 23 0 11-11 20-24 20H42z"
          fill={`url(#${gradId})`}
        />
        <ellipse cx="106" cy="81" rx="70" ry="11" fill={`url(#${shadeId})`} filter={`url(#${blurId})`} />
        <circle cx="72" cy="48" r="24" fill={`url(#${highlightId})`} />
        <circle cx="128" cy="54" r="24" fill={`url(#${highlightId})`} />
      </svg>
    );
  }

  return (
    <svg viewBox="0 0 280 140" className="xp-cloud-svg" aria-hidden="true">
      <defs>
        <linearGradient id={gradId} x1="0.25" y1="0" x2="0.5" y2="1">
          <stop offset="0%" stopColor="#ffffff" stopOpacity="0.98" />
          <stop offset="62%" stopColor="#f4f9ff" stopOpacity="0.95" />
          <stop offset="100%" stopColor="#c9dff3" stopOpacity="0.88" />
        </linearGradient>
        <linearGradient id={shadeId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#d9eaf8" stopOpacity="0" />
          <stop offset="100%" stopColor="#99bfe4" stopOpacity="0.48" />
        </linearGradient>
        <radialGradient id={highlightId} cx="36%" cy="28%" r="50%">
          <stop offset="0%" stopColor="#ffffff" stopOpacity="0.96" />
          <stop offset="100%" stopColor="#ffffff" stopOpacity="0" />
        </radialGradient>
        <filter id={blurId} x="-10%" y="-10%" width="120%" height="120%">
          <feGaussianBlur stdDeviation="2" />
        </filter>
      </defs>

      <path
        d="M52 110c-20 0-36-13-36-29 0-14 11-26 26-28 5-20 24-35 47-35 12 0 24 5 32 13 9-14 25-23 44-23 26 0 48 19 50 43 17 3 30 15 30 31 0 16-15 28-34 28H52z"
        fill="#b3d2ef"
        fillOpacity="0.3"
        transform="translate(0, 5)"
        filter={`url(#${blurId})`}
      />
      <path
        d="M52 108c-20 0-36-13-36-29 0-14 11-26 26-28 5-20 24-35 47-35 12 0 24 5 32 13 9-14 25-23 44-23 26 0 48 19 50 43 17 3 30 15 30 31 0 16-15 28-34 28H52z"
        fill={`url(#${gradId})`}
      />
      <ellipse cx="140" cy="94" rx="96" ry="14" fill={`url(#${shadeId})`} filter={`url(#${blurId})`} />
      <circle cx="88" cy="52" r="32" fill={`url(#${highlightId})`} />
      <circle cx="164" cy="45" r="38" fill={`url(#${highlightId})`} />
      <circle cx="212" cy="76" r="24" fill={`url(#${highlightId})`} />
      <circle cx="48" cy="74" r="22" fill={`url(#${highlightId})`} />
    </svg>
  );
}

function LiquidGlassBubbleSvg({ id }: { id: string }) {
  const filmId = `bubble-film-${id}`;
  const iridId = `bubble-irid-${id}`;
  const specId = `bubble-spec-${id}`;

  return (
    <svg viewBox="0 0 100 100" className="xp-bubble-svg" aria-hidden="true">
      <defs>
        <radialGradient id={filmId} cx="46%" cy="46%" r="50%">
          <stop offset="0%" stopColor="#ffffff" stopOpacity="0.02" />
          <stop offset="58%" stopColor="#daf6ff" stopOpacity="0.06" />
          <stop offset="82%" stopColor="#9be7ff" stopOpacity="0.2" />
          <stop offset="94%" stopColor="#ffd2f1" stopOpacity="0.28" />
          <stop offset="100%" stopColor="#ffffff" stopOpacity="0.58" />
        </radialGradient>

        <linearGradient id={iridId} x1="0.1" y1="0.1" x2="0.9" y2="0.9">
          <stop offset="0%" stopColor="#ffffff" stopOpacity="0.88" />
          <stop offset="28%" stopColor="#82f2ff" stopOpacity="0.72" />
          <stop offset="55%" stopColor="#a7f3d0" stopOpacity="0.55" />
          <stop offset="78%" stopColor="#f9b4e8" stopOpacity="0.7" />
          <stop offset="100%" stopColor="#b5e8ff" stopOpacity="0.82" />
        </linearGradient>

        <radialGradient id={specId} cx="32%" cy="26%" r="28%">
          <stop offset="0%" stopColor="#ffffff" stopOpacity="0.9" />
          <stop offset="55%" stopColor="#ffffff" stopOpacity="0.25" />
          <stop offset="100%" stopColor="#ffffff" stopOpacity="0" />
        </radialGradient>
      </defs>

      <circle
        cx="50"
        cy="50"
        r="47"
        fill={`url(#${filmId})`}
        stroke={`url(#${iridId})`}
        strokeWidth="1.8"
      />

      <circle cx="50" cy="50" r="45.5" fill={`url(#${specId})`} />

      {/* Curved upper-left Liquid Glass specular reflection */}
      <path
        d="M22 44c2-16 14-26 30-28"
        fill="none"
        stroke="#ffffff"
        strokeOpacity="0.78"
        strokeWidth="3.2"
        strokeLinecap="round"
      />
      <circle cx="30" cy="28" r="3.4" fill="#ffffff" fillOpacity="0.88" />

      {/* Subtle lower-right iridescent bounce arc */}
      <path
        d="M58 84c13-2 22-11 25-24"
        fill="none"
        stroke="#ffd4f2"
        strokeOpacity="0.52"
        strokeWidth="2.1"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function SkyBackdrop() {
  const [rainBursts, setRainBursts] = useState<Record<string, number>>({});
  const timersRef = useRef<Record<string, number>>({});

  useEffect(() => {
    const timers = timersRef.current;
    return () => {
      Object.values(timers).forEach((timerId) => window.clearTimeout(timerId));
    };
  }, []);

  const triggerCloudRain = (cloudId: string) => {
    const existingTimer = timersRef.current[cloudId];
    if (existingTimer) {
      window.clearTimeout(existingTimer);
    }

    setRainBursts((prev) => ({
      ...prev,
      [cloudId]: (prev[cloudId] ?? 0) + 1,
    }));

    timersRef.current[cloudId] = window.setTimeout(() => {
      setRainBursts((prev) => {
        const next = { ...prev };
        delete next[cloudId];
        return next;
      });
      delete timersRef.current[cloudId];
    }, RAIN_DURATION_MS);
  };

  return (
    <div className="xp-sky-accents">
      {BUBBLES.map((bubble) => (
        <div
          key={bubble.id}
          className={bubble.className}
          style={{ width: bubble.size, height: bubble.size }}
          aria-hidden="true"
        >
          <LiquidGlassBubbleSvg id={bubble.id} />
        </div>
      ))}

      {CLOUDS.map((cloud) => {
        const burstId = rainBursts[cloud.id];
        const isRaining = Boolean(burstId);

        return (
          <div key={cloud.id} className={`xp-cloud-slot xp-cloud-slot--${cloud.id}`}>
            <button
              type="button"
              className={`${cloud.className}${isRaining ? " xp-cloud-btn--raining" : ""}`}
              aria-label={cloud.label}
              aria-pressed={isRaining}
              onClick={() => triggerCloudRain(cloud.id)}
            >
              <CumulusCloudSvg id={cloud.id} variant={cloud.variant} />
            </button>

            {isRaining && (
              <div key={burstId} className="xp-rain" aria-hidden="true">
                {RAINDROPS.map((drop, index) => (
                  <span
                    key={index}
                    className="xp-raindrop"
                    style={{
                      left: drop.left,
                      height: `${drop.height}px`,
                      animationDelay: drop.delay,
                      animationDuration: drop.duration,
                    }}
                  />
                ))}
              </div>
            )}
          </div>
        );
      })}

      <img
        src="/dripgoku.png"
        alt=""
        aria-hidden="true"
        draggable={false}
        className="xp-backdrop-character"
      />
    </div>
  );
}
