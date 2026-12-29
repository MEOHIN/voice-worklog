// 여러 화면이 함께 쓰는 모양. 색과 글자 크기의 이름은 app/globals.css에 있다.
import type { ReactNode } from "react";

const VARIANT = {
  primary: "bg-brand text-white hover:bg-brand-strong",
  dark: "bg-ink text-white hover:bg-ink-sub",
  secondary: "bg-fill text-ink hover:bg-fill-strong",
  weak: "bg-brand-weak text-brand-strong",
  ghost: "text-brand-strong hover:bg-brand-weak",
};
const SIZE = {
  xl: "h-14 px-8 rounded-full text-cta",
  l: "h-12 px-5 rounded-btn-l text-cta",
  m: "h-10 px-4 rounded-btn-m text-body font-semibold hit",
  s: "h-8 px-3 rounded-btn-s text-small font-semibold hit",
};

export const button = (variant: keyof typeof VARIANT, size: keyof typeof SIZE) =>
  `press inline-flex shrink-0 items-center justify-center gap-2 whitespace-nowrap transition-colors disabled:opacity-30 ${VARIANT[variant]} ${SIZE[size]}`;

export const link =
  "hit inline-flex items-center gap-1 font-semibold text-brand-strong underline-offset-4 hover:underline";

export const field =
  "rounded-field border border-line bg-fill text-body text-ink outline-none transition-colors placeholder:text-ink-sub focus:border-brand focus:bg-surface focus:ring-[0.5px] focus:ring-brand";

export const badge =
  "inline-flex h-[22px] items-center gap-1 rounded-badge px-1.5 text-caption whitespace-nowrap";

// 항목 줄의 아이콘 단추. 44px로 누르기 쉽게 하되 위아래 여백은 줄 높이를 늘리지 않는다
export const iconButton =
  "-my-2.5 flex h-11 w-9 shrink-0 items-center justify-center rounded-btn-m text-ink-muted transition-colors";

const ICON = {
  mic: "M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3ZM5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21",
  stop: "M8 7h8a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1Z",
  trash: "M4.5 7h15M9.5 7V4.5h5V7M6.5 7l.8 12.5h9.4L17.5 7M10 11v5M14 11v5",
  check: "m5 12.5 4.5 4.5L19 7.5",
  alert: "M12 8v5M12 16.5v.01M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17Z",
  left: "m14.5 6-6 6 6 6",
  right: "m9.5 6 6 6-6 6",
  down: "m6 9.5 6 6 6-6",
  grip: "M9 6v.01M9 12v.01M9 18v.01M15 6v.01M15 12v.01M15 18v.01",
};

export function Icon({ name, size = 16 }: { name: keyof typeof ICON; size?: 16 | 20 | 24 }) {
  return (
    <svg
      aria-hidden
      className="shrink-0"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill={name === "stop" ? "currentColor" : "none"}
      stroke="currentColor"
      strokeWidth={name === "grip" ? 3 : size === 16 ? 2.25 : 1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={ICON[name]} />
    </svg>
  );
}

export function Dots() {
  return (
    <span aria-hidden className="inline-flex shrink-0 gap-1">
      {[0, 160, 320].map((delay) => (
        <span
          key={delay}
          className="size-1.5 animate-dot rounded-full bg-current"
          style={{ animationDelay: `${delay}ms` }}
        />
      ))}
    </span>
  );
}

const TONE = {
  info: "bg-brand-weak text-brand-strong",
  warning: "bg-warning-weak text-warning-strong",
  danger: "bg-danger-weak text-danger-strong",
};

export function Notice({
  tone,
  role,
  action,
  onClose,
  children,
}: {
  tone: keyof typeof TONE;
  role?: "alert" | "status";
  action?: { label: string; onClick: () => void };
  onClose?: () => void;
  children: ReactNode;
}) {
  return (
    <div
      role={role}
      className={`flex flex-wrap items-center gap-x-4 gap-y-2 rounded-2xl px-5 py-3.5 text-body ${TONE[tone]}`}
    >
      <div className="min-w-0 flex-1 basis-48">{children}</div>
      {(action || onClose) && (
        <div className="ml-auto flex shrink-0 gap-5">
          {action && (
            <button
              type="button"
              className="hit shrink-0 font-semibold underline underline-offset-4"
              onClick={action.onClick}
            >
              {action.label}
            </button>
          )}
          {onClose && (
            <button type="button" className="hit shrink-0 font-semibold" onClick={onClose}>
              닫기
            </button>
          )}
        </div>
      )}
    </div>
  );
}
