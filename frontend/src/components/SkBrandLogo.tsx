import { useId } from "react";

export interface SkBrandLogoProps {
  size?: number;
  showWordmark?: boolean;
  className?: string;
}

/**
 * Modular SK monogram mark + wordmark lockup matching public/favicon.svg.
 */
export function SkBrandLogo({
  size = 32,
  showWordmark = true,
  className,
}: SkBrandLogoProps) {
  const gradientId = useId();
  const rootClassName = className
    ? `sk-brand-lockup ${className}`
    : "sk-brand-lockup";

  return (
    <span className={rootClassName}>
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 40 40"
        width={size}
        height={size}
        fill="none"
        aria-hidden="true"
        className="sk-brand-mark"
      >
        <defs>
          <linearGradient
            id={gradientId}
            x1="2"
            y1="2"
            x2="38"
            y2="38"
            gradientUnits="userSpaceOnUse"
          >
            <stop offset="0%" stopColor="#1e293b" />
            <stop offset="55%" stopColor="#312e81" />
            <stop offset="100%" stopColor="#4338ca" />
          </linearGradient>
        </defs>
        <rect
          x="2"
          y="2"
          width="36"
          height="36"
          rx="10"
          fill={`url(#${gradientId})`}
        />
        <rect
          x="2.75"
          y="2.75"
          width="34.5"
          height="34.5"
          rx="9.25"
          stroke="#ffffff"
          strokeOpacity="0.18"
          strokeWidth="1.5"
        />
        <path
          d="M18.6 14.5C17.9 13.0 16.3 12.3 14.2 12.3C11.4 12.3 9.7 13.7 9.7 15.8C9.7 17.8 11.3 18.8 14.3 19.6C17.4 20.4 19.1 21.5 19.1 23.9C19.1 26.2 17.2 27.7 14.1 27.7C11.8 27.7 10.1 26.9 9.3 25.3"
          stroke="#ffffff"
          strokeWidth="2.85"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M23.2 12.4V27.6M30.6 12.4L23.5 20.0M25.5 18.0L30.8 27.6"
          stroke="#ffffff"
          strokeWidth="2.85"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      {showWordmark ? <span className="sk-brand-wordmark">SK</span> : null}
    </span>
  );
}
