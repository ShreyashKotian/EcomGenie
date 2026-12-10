import { useEffect, useId, useMemo, useState } from "react";
import { Link, useParams } from "react-router";
import { ResponsiveImage } from "../components/ResponsiveImage";
import { useAddCartItem } from "../hooks/useCart";
import { useProduct } from "../hooks/useCatalog";
import { extractApiError } from "../lib/api";
import { sanitizePlainTextParagraphs } from "../lib/sanitize";
import { useAuthStore } from "../stores/authStore";
import { useGuestCartStore } from "../stores/guestCartStore";
import { formatINR, type ProductVariantDTO } from "../types/api";

export function ProductDetailPage() {
  const { slug } = useParams<{ slug: string }>();
  const productQuery = useProduct(slug);
  const accessToken = useAuthStore((state) => state.accessToken);
  const addGuestItem = useGuestCartStore((state) => state.addItem);
  const addServerCartItem = useAddCartItem();

  const [selectedSize, setSelectedSize] = useState<string>("");
  const [selectedColor, setSelectedColor] = useState<string>("");
  const [activeImage, setActiveImage] = useState<string>("");
  const [quantity, setQuantity] = useState<number>(1);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const qtyInputId = useId();
  const product = productQuery.data;

  const galleryUrls = useMemo(() => {
    if (!product) return [];
    const candidates = [
      product.primary_image_url,
      ...(product.gallery_images ?? []),
      ...product.variants.map((v) => v.image_url ?? ""),
    ];
    const seen = new Set<string>();
    const ordered: string[] = [];
    for (const raw of candidates) {
      const trimmed = raw.trim();
      if (trimmed && !seen.has(trimmed)) {
        seen.add(trimmed);
        ordered.push(trimmed);
      }
    }
    return ordered;
  }, [product]);

  useEffect(() => {
    if (!product) {
      setSelectedSize("");
      setSelectedColor("");
      setActiveImage("");
      return;
    }
    const primaryUrl = product.primary_image_url?.trim() || galleryUrls[0] || "";
    if (product.variants.length === 0) {
      setSelectedSize("");
      setSelectedColor("");
      setActiveImage(primaryUrl);
      return;
    }
    const preferredVariant =
      product.variants.find((v) => v.stock > 0) ?? product.variants[0];
    setSelectedSize(preferredVariant.size);
    setSelectedColor(preferredVariant.color);
    setActiveImage(preferredVariant.image_url?.trim() || primaryUrl);
    setQuantity(1);
    setStatusMessage(null);
    setErrorMessage(null);
  }, [product, galleryUrls]);

  const availableSizes = useMemo(() => {
    if (!product) return [];
    return Array.from(new Set(product.variants.map((v) => v.size)));
  }, [product]);

  const availableColorsForSize = useMemo(() => {
    if (!product) return [];
    const matching = selectedSize
      ? product.variants.filter((v) => v.size === selectedSize)
      : product.variants;
    return Array.from(new Set(matching.map((v) => v.color)));
  }, [product, selectedSize]);

  const selectedVariant: ProductVariantDTO | undefined = useMemo(() => {
    if (!product) return undefined;
    return (
      product.variants.find(
        (v) => v.size === selectedSize && v.color === selectedColor
      ) ?? product.variants.find((v) => v.size === selectedSize)
    );
  }, [product, selectedSize, selectedColor]);

  const safeParagraphs = useMemo(
    () => sanitizePlainTextParagraphs(product?.description ?? ""),
    [product?.description]
  );

  const handleSizeSelect = (nextSize: string) => {
    setSelectedSize(nextSize);
    setStatusMessage(null);
    setErrorMessage(null);
    if (!product) return;
    const exactMatch = product.variants.find(
      (v) => v.size === nextSize && v.color === selectedColor
    );
    const nextVariant =
      exactMatch ??
      product.variants.find((v) => v.size === nextSize && v.stock > 0) ??
      product.variants.find((v) => v.size === nextSize);
    if (nextVariant) {
      if (!exactMatch) {
        setSelectedColor(nextVariant.color);
      }
      if (nextVariant.image_url?.trim()) {
        setActiveImage(nextVariant.image_url.trim());
      }
    }
    setQuantity(1);
  };

  const handleColorSelect = (nextColor: string) => {
    setSelectedColor(nextColor);
    setQuantity(1);
    setStatusMessage(null);
    setErrorMessage(null);
    if (!product) return;
    const nextVariant =
      product.variants.find(
        (v) => v.size === selectedSize && v.color === nextColor
      ) ?? product.variants.find((v) => v.color === nextColor);
    if (nextVariant?.image_url?.trim()) {
      setActiveImage(nextVariant.image_url.trim());
    }
  };

  const handleAddToCart = async () => {
    if (!product || !selectedVariant || selectedVariant.stock < 1) {
      return;
    }
    const clampedQty = Math.max(
      1,
      Math.min(Math.trunc(quantity), selectedVariant.stock)
    );
    setStatusMessage(null);
    setErrorMessage(null);

    if (accessToken) {
      try {
        await addServerCartItem.mutateAsync({
          variant_id: selectedVariant.id,
          quantity: clampedQty,
        });
        setStatusMessage(`Added ${clampedQty} × ${product.title} to your cart.`);
      } catch (err) {
        setErrorMessage(
          extractApiError(err, "Could not add item to cart.").message
        );
      }
    } else {
      addGuestItem({
        variant_id: selectedVariant.id,
        quantity: clampedQty,
        product_title: product.title,
        product_slug: product.slug,
        primary_image_url:
          selectedVariant.image_url?.trim() || product.primary_image_url,
        sku: selectedVariant.sku,
        size: selectedVariant.size,
        color: selectedVariant.color,
        unit_price: selectedVariant.price,
        available_stock: selectedVariant.stock,
      });
      setStatusMessage(`Added ${clampedQty} × ${product.title} to your cart.`);
    }
  };

  if (productQuery.isLoading) {
    return (
      <div className="container">
        <div className="state-panel" role="status" aria-live="polite">
          Loading product details...
        </div>
      </div>
    );
  }

  if (productQuery.isError || !product) {
    const apiErr = extractApiError(
      productQuery.error,
      "Product could not be found."
    );
    return (
      <div className="container">
        <div className="state-panel" role="alert">
          <h1 style={{ marginTop: 0, fontSize: "1.4rem" }}>
            {apiErr.status === 404 ? "Product Not Found" : "Unable to Load Product"}
          </h1>
          <p style={{ color: "var(--text-secondary)" }}>{apiErr.message}</p>
          <div
            style={{
              display: "flex",
              gap: "0.75rem",
              justifyContent: "center",
              flexWrap: "wrap",
            }}
          >
            <Link to="/shop" className="btn btn-primary btn-sm">
              Back to Shop
            </Link>
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={() => void productQuery.refetch()}
            >
              Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  const displayPrice = selectedVariant?.price ?? product.base_price;
  const stockCount = selectedVariant?.stock ?? 0;
  const isOutOfStock = !selectedVariant || stockCount < 1;
  const activeImageSrc =
    activeImage || product.primary_image_url || galleryUrls[0] || "";
  const activeIndex = Math.max(0, galleryUrls.indexOf(activeImageSrc));

  const handleStepPhoto = (delta: number) => {
    if (galleryUrls.length <= 1) return;
    const nextIdx =
      (activeIndex + delta + galleryUrls.length) % galleryUrls.length;
    setActiveImage(galleryUrls[nextIdx]);
  };

  return (
    <div className="container">
      <nav className="breadcrumb" aria-label="Breadcrumb">
        <Link to="/shop" className="text-link">
          Shop
        </Link>
        <span aria-hidden="true">/</span>
        <Link
          to={`/shop?category=${encodeURIComponent(product.category.slug)}`}
          className="text-link"
        >
          {product.category.name}
        </Link>
        <span aria-hidden="true">/</span>
        <span>{product.title}</span>
      </nav>

      <div className="pdp-layout">
        <div className="pdp-gallery">
          <div className="pdp-media">
            <ResponsiveImage
              src={activeImageSrc}
              alt={product.title}
              width={800}
              height={800}
              priority={true}
            />
          </div>

          {galleryUrls.length > 1 ? (
            <>
              <div className="pdp-gallery-controls">
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  aria-label="Previous product photo"
                  onClick={() => handleStepPhoto(-1)}
                >
                  &larr; Prev
                </button>
                <span className="pdp-gallery-counter" aria-live="polite">
                  {activeIndex + 1} / {galleryUrls.length}
                </span>
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  aria-label="Next product photo"
                  onClick={() => handleStepPhoto(1)}
                >
                  Next &rarr;
                </button>
              </div>

              <ul
                className="pdp-gallery-thumbs"
                role="list"
                aria-label="Product photo thumbnails"
              >
                {galleryUrls.map((url, index) => (
                  <li key={url} className="pdp-gallery-thumb-item">
                    <button
                      type="button"
                      className="pdp-gallery-thumb-btn"
                      aria-label={`View product photo ${index + 1} of ${galleryUrls.length}`}
                      aria-pressed={activeImageSrc === url}
                      onClick={() => setActiveImage(url)}
                    >
                      <ResponsiveImage
                        src={url}
                        alt={`${product.title} view ${index + 1}`}
                        width={120}
                        height={120}
                        priority={false}
                      />
                    </button>
                  </li>
                ))}
              </ul>
            </>
          ) : null}
        </div>

        <div className="pdp-details">
          <div>
            <h1 style={{ margin: "0 0 0.5rem", fontSize: "2rem" }}>
              {product.title}
            </h1>
            <p className="pdp-price">{formatINR(displayPrice)}</p>
          </div>

          {product.variants.length === 0 ? (
            <div className="alert alert-error" role="status">
              No active variants are currently available for this product.
            </div>
          ) : (
            <>
              <div className="variant-group">
                <span className="field-label">Size: {selectedSize}</span>
                <div className="variant-options" role="group" aria-label="Select size">
                  {availableSizes.map((size) => (
                    <button
                      key={size}
                      type="button"
                      className="variant-pill"
                      aria-pressed={selectedSize === size}
                      onClick={() => handleSizeSelect(size)}
                    >
                      {size}
                    </button>
                  ))}
                </div>
              </div>

              <div className="variant-group">
                <span className="field-label">Color: {selectedColor}</span>
                <div className="variant-options" role="group" aria-label="Select color">
                  {availableColorsForSize.map((color) => (
                    <button
                      key={color}
                      type="button"
                      className="variant-pill"
                      aria-pressed={selectedColor === color}
                      onClick={() => handleColorSelect(color)}
                    >
                      {color}
                    </button>
                  ))}
                </div>
              </div>

              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  flexWrap: "wrap",
                  gap: "0.75rem",
                }}
              >
                <span
                  className={`badge ${
                    isOutOfStock ? "badge-out-stock" : "badge-in-stock"
                  }`}
                >
                  {isOutOfStock
                    ? "Out of Stock"
                    : stockCount <= 5
                      ? `Low stock: only ${stockCount} left`
                      : `In Stock (${stockCount} available)`}
                </span>
                {selectedVariant ? (
                  <span style={{ fontSize: "0.825rem", color: "var(--text-muted)" }}>
                    SKU: {selectedVariant.sku}
                  </span>
                ) : null}
              </div>

              <div
                style={{
                  display: "flex",
                  gap: "1rem",
                  alignItems: "flex-end",
                  flexWrap: "wrap",
                }}
              >
                <div className="field-group" style={{ width: "110px" }}>
                  <label htmlFor={qtyInputId} className="field-label">
                    Quantity
                  </label>
                  <input
                    id={qtyInputId}
                    type="text"
                    inputMode="numeric"
                    className="field-input"
                    disabled={isOutOfStock}
                    value={String(quantity)}
                    onChange={(e) => {
                      const digits = e.target.value.replace(/[^0-9]/g, "");
                      const parsed = Number.parseInt(digits || "1", 10);
                      const maxAllowed = Math.max(1, stockCount);
                      setQuantity(Math.max(1, Math.min(parsed, maxAllowed)));
                    }}
                  />
                </div>

                <button
                  type="button"
                  className="btn btn-primary"
                  style={{ flex: 1, minWidth: "200px" }}
                  disabled={isOutOfStock || addServerCartItem.isPending}
                  onClick={() => void handleAddToCart()}
                >
                  {addServerCartItem.isPending
                    ? "Adding..."
                    : isOutOfStock
                      ? "Out of Stock"
                      : "Add to Cart"}
                </button>
              </div>
            </>
          )}

          {statusMessage ? (
            <div className="alert alert-success" role="status" aria-live="polite">
              <span>{statusMessage} </span>
              <Link to="/cart" className="text-link">
                View Cart &rarr;
              </Link>
            </div>
          ) : null}

          {errorMessage ? (
            <div className="alert alert-error" role="alert">
              {errorMessage}
            </div>
          ) : null}

          <div className="pdp-description">
            <h2 style={{ margin: "0 0 0.75rem", fontSize: "1.1rem", color: "var(--text-primary)" }}>
              Product Details
            </h2>
            {safeParagraphs.length === 0 ? (
              <p style={{ margin: 0 }}>No additional description provided.</p>
            ) : (
              safeParagraphs.map((paragraph, index) => (
                <p
                  key={index}
                  style={{ margin: index === 0 ? "0" : "0.75rem 0 0" }}
                >
                  {paragraph}
                </p>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
