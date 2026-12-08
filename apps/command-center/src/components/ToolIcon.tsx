import type { JSX } from "react";

const iconClass = "h-5 w-5";

function AidaIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" fill="none" aria-hidden>
      <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="1.5" />
      <circle cx="12" cy="12" r="10" stroke="url(#aida-icon-ring)" strokeWidth="1.5" opacity="0.9" />
      <defs>
        <linearGradient id="aida-icon-ring" x1="2" y1="12" x2="22" y2="12">
          <stop offset="0%" stopColor="#22d3ee" />
          <stop offset="100%" stopColor="#006E46" />
        </linearGradient>
      </defs>
      <text
        x="12"
        y="13.5"
        textAnchor="middle"
        fontSize="6.5"
        fontWeight="700"
        fill="currentColor"
        fontFamily="system-ui, sans-serif"
        letterSpacing="0.5"
      >
        AI
      </text>
    </svg>
  );
}

function RobotIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="5" y="8" width="14" height="12" rx="2" />
      <circle cx="9.5" cy="13" r="1.25" fill="currentColor" stroke="none" />
      <circle cx="14.5" cy="13" r="1.25" fill="currentColor" stroke="none" />
      <path d="M12 4v4M8 4h8" strokeLinecap="round" />
    </svg>
  );
}

function ApiIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M8 9l-4 3 4 3M16 9l4 3-4 3M14 6l-4 12" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function ChartIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M4 19V5M4 19h16M8 15v-3M12 15V9M16 15V6" strokeLinecap="round" />
    </svg>
  );
}

function MetricsIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M4 18h16M7 14l3-4 3 2 4-6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function MlIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <circle cx="12" cy="12" r="3" />
      <path d="M12 2v4M12 18v4M2 12h4M18 12h4M4.9 4.9l2.8 2.8M16.3 16.3l2.8 2.8M4.9 19.1l2.8-2.8M16.3 7.7l2.8-2.8" strokeLinecap="round" />
    </svg>
  );
}

function StreamIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M4 8c4-4 12-4 16 0M4 16c4 4 12 4 16 0" strokeLinecap="round" />
    </svg>
  );
}

function IotIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <circle cx="12" cy="12" r="2" />
      <path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1l2.1-2.1M17 7l2.1-2.1" strokeLinecap="round" />
    </svg>
  );
}

function MqttIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M8 12h8M12 8v8" strokeLinecap="round" />
      <rect x="3" y="3" width="18" height="18" rx="3" />
    </svg>
  );
}

function StorageIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <ellipse cx="12" cy="6" rx="8" ry="3" />
      <path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6" />
    </svg>
  );
}

function DocsIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M8 4h8l4 4v12H8V4z" />
      <path d="M16 4v4h4M10 12h6M10 16h6" strokeLinecap="round" />
    </svg>
  );
}

function DefaultIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="4" y="4" width="16" height="16" rx="2" />
      <path d="M9 9h6v6H9z" />
    </svg>
  );
}

const ICON_MAP: Record<string, () => JSX.Element> = {
  aida: AidaIcon,
  robot: RobotIcon,
  api: ApiIcon,
  chart: ChartIcon,
  metrics: MetricsIcon,
  ml: MlIcon,
  stream: StreamIcon,
  iot: IotIcon,
  mqtt: MqttIcon,
  storage: StorageIcon,
  docs: DocsIcon,
};

interface ToolIconProps {
  name?: string;
  size?: "sm" | "md" | "lg";
}

export function ToolIcon({ name, size = "md" }: ToolIconProps) {
  const Icon = (name && ICON_MAP[name]) || DefaultIcon;
  const sizeClass =
    size === "sm" ? "h-9 w-9" : size === "lg" ? "h-14 w-14" : "h-11 w-11";
  const svgScale = size === "lg" ? "scale-125" : "";

  return (
    <span
      className={`flex shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-brand/20 to-gold/10 text-gold-light ring-1 ring-white/10 ${sizeClass}`}
      aria-hidden
    >
      <span className={svgScale}>
        <Icon />
      </span>
    </span>
  );
}
