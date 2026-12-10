import { Link } from "react-router";
import { ProductCard } from "../components/ProductCard";
import { ResponsiveImage } from "../components/ResponsiveImage";
import { useCategories, useProducts } from "../hooks/useCatalog";
import { useSiteConfig } from "../hooks/useSiteConfig";
import { extractApiError } from "../lib/api";

const HERO_ARTWORK_URI =
  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='1200' height='640' viewBox='0 0 1200 640'%3E%3Cdefs%3E%3ClinearGradient id='g' x1='0%25' y1='0%25' x2='100%25' y2='100%25'%3E%3Cstop offset='0%25' stop-color='%231e293b'/%3E%3Cstop offset='100%25' stop-color='%234338ca'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='1200' height='640' fill='url(%23g)'/%3E%3Ccircle cx='960' cy='180' r='220' fill='%23ffffff' fill-opacity='0.08'/%3E%3Ccircle cx='240' cy='520' r='260' fill='%23ffffff' fill-opacity='0.06'/%3E%3Ctext x='80' y='300' fill='%23ffffff' font-family='system-ui,sans-serif' font-size='48' font-weight='800'%3ECrafted Essentials%3C/text%3E%3Ctext x='80' y='362' fill='%23e0e7ff' font-family='system-ui,sans-serif' font-size='24'%3EEveryday wardrobe%2C tech%2C and home pieces%3C/text%3E%3C/svg%3E";

export function HomePage() {
  const { config } = useSiteConfig();
  const categoriesQuery = useCategories();
  const featuredProductsQuery = useProducts({
    ordering: "-created_at",
    page: 1,
  });

  const featuredProducts = (featuredProductsQuery.data?.results ?? []).slice(0, 8);
  const categories = categoriesQuery.data ?? [];
  const brandName = config.brand_name.trim() || "SK";

  return (
    <div className="container">
      <section className="hero-section" aria-labelledby="hero-heading">
        <div>
          <span className="hero-eyebrow">{config.hero_eyebrow}</span>
          <h1 id="hero-heading" className="hero-title">
            {config.hero_headline}
          </h1>
          <p className="hero-subtitle">{config.hero_subtitle}</p>
          <div className="hero-actions">
            <Link to="/shop" className="btn btn-primary">
              {config.hero_primary_cta_label}
            </Link>
            <Link to="/cart" className="btn btn-outline">
              {config.hero_secondary_cta_label}
            </Link>
          </div>
        </div>

        <div className="hero-media">
          <ResponsiveImage
            src={HERO_ARTWORK_URI}
            alt={`${brandName} seasonal collection showcase`}
            width={1200}
            height={640}
            priority={true}
          />
        </div>
      </section>

      <section className="section-block" aria-labelledby="categories-heading">
        <div className="section-header">
          <h2 id="categories-heading" className="section-title">
            Browse Categories
          </h2>
          <Link to="/shop" className="text-link">
            Explore all products &rarr;
          </Link>
        </div>

        {categoriesQuery.isLoading ? (
          <div className="state-panel" role="status" aria-live="polite">
            Loading categories...
          </div>
        ) : categoriesQuery.isError ? (
          <div className="state-panel" role="alert">
            <p style={{ marginTop: 0 }}>
              {extractApiError(categoriesQuery.error, "Unable to load categories.").message}
            </p>
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={() => void categoriesQuery.refetch()}
            >
              Retry
            </button>
          </div>
        ) : categories.length === 0 ? (
          <div className="state-panel">
            No active categories available right now.
          </div>
        ) : (
          <div className="category-grid">
            {categories.map((category) => (
              <Link
                key={category.id}
                to={`/shop?category=${encodeURIComponent(category.slug)}`}
                className="category-card"
              >
                <span>{category.name}</span>
                <span aria-hidden="true">&rarr;</span>
              </Link>
            ))}
          </div>
        )}
      </section>

      <section className="section-block" aria-labelledby="featured-heading">
        <div className="section-header">
          <h2 id="featured-heading" className="section-title">
            Featured Arrivals
          </h2>
          <Link to="/shop" className="text-link">
            View full catalog &rarr;
          </Link>
        </div>

        {featuredProductsQuery.isLoading ? (
          <div className="state-panel" role="status" aria-live="polite">
            Loading featured products...
          </div>
        ) : featuredProductsQuery.isError ? (
          <div className="state-panel" role="alert">
            <p style={{ marginTop: 0 }}>
              {
                extractApiError(
                  featuredProductsQuery.error,
                  "Unable to load featured products."
                ).message
              }
            </p>
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={() => void featuredProductsQuery.refetch()}
            >
              Retry
            </button>
          </div>
        ) : featuredProducts.length === 0 ? (
          <div className="state-panel">
            <p style={{ marginTop: 0 }}>No featured products published yet.</p>
            <Link to="/shop" className="btn btn-outline btn-sm">
              Visit Catalog
            </Link>
          </div>
        ) : (
          <div className="catalog-grid">
            {featuredProducts.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
