const PLACEHOLDER_SVG_DATA_URI =
  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='800' height='800' viewBox='0 0 800 800'%3E%3Crect width='800' height='800' fill='%23eef2ff'/%3E%3Ctext x='50%25' y='50%25' dominant-baseline='middle' text-anchor='middle' fill='%234338ca' font-family='system-ui,sans-serif' font-size='28' font-weight='600'%3EEcomSite%3C/text%3E%3C/svg%3E";

export interface ResponsiveImageProps {
  src: string;
  alt: string;
  width: number;
  height: number;
  /**
   * Set `priority={true}` ONLY on the primary Hero or PDP image.
   * Applies `fetchpriority="high"` + `<picture>` and NEVER `loading="lazy"`.
   */
  priority?: boolean;
  className?: string;
}

function buildCloudinaryFormatUrl(url: string, format: "avif" | "webp" | "auto"): string | null {
  if (!url.includes("res.cloudinary.com") || !url.includes("/image/upload/")) {
    return null;
  }
  const transform = format === "auto" ? "f_auto,q_auto" : `f_${format},q_auto`;
  return url.replace("/image/upload/", `/image/upload/${transform}/`);
}

export function ResponsiveImage({
  src,
  alt,
  width,
  height,
  priority = false,
  className,
}: ResponsiveImageProps) {
  const effectiveSrc = src?.trim() ? src.trim() : PLACEHOLDER_SVG_DATA_URI;
  const avifUrl = buildCloudinaryFormatUrl(effectiveSrc, "avif");
  const webpUrl = buildCloudinaryFormatUrl(effectiveSrc, "webp");
  const autoUrl = buildCloudinaryFormatUrl(effectiveSrc, "auto") ?? effectiveSrc;

  if (priority) {
    return (
      <picture>
        {avifUrl ? <source srcSet={avifUrl} type="image/avif" /> : null}
        {webpUrl ? <source srcSet={webpUrl} type="image/webp" /> : null}
        <img
          src={autoUrl}
          alt={alt}
          width={width}
          height={height}
          fetchPriority="high"
          decoding="sync"
          className={className}
        />
      </picture>
    );
  }

  return (
    <picture>
      {avifUrl ? <source srcSet={avifUrl} type="image/avif" /> : null}
      {webpUrl ? <source srcSet={webpUrl} type="image/webp" /> : null}
      <img
        src={autoUrl}
        alt={alt}
        width={width}
        height={height}
        loading="lazy"
        decoding="async"
        className={className}
      />
    </picture>
  );
}
