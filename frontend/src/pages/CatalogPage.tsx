import {
  useCallback,
  useEffect,
  useId,
  useRef,
  useState,
  type FormEvent,
} from "react";
import { useSearchParams } from "react-router";
import { ProductCard } from "../components/ProductCard";
import { useCategories, useProducts } from "../hooks/useCatalog";
import { extractApiError } from "../lib/api";
import { useImeSafeEnter } from "../lib/ime";
import { useUiStore } from "../stores/uiStore";
import { formatINR, type ProductOrdering } from "../types/api";

const PAGE_SIZE = 20;

const VALID_ORDERINGS: ReadonlySet<string> = new Set([
  "-created_at",
  "base_price",
  "-base_price",
]);

function parseOrdering(raw: string | null): ProductOrdering {
  if (raw && VALID_ORDERINGS.has(raw)) {
    return raw as ProductOrdering;
  }
  return "-created_at";
}

function parsePage(raw: string | null): number {
  const parsed = Number.parseInt(raw ?? "1", 10);
  return Number.isFinite(parsed) && parsed >= 1 ? parsed : 1;
}

export function CatalogPage() {
  const [searchParams, setSearchParams] = useSearchParams();

  const urlCategory = searchParams.get("category") ?? "";
  const urlMinPrice = searchParams.get("min_price") ?? "";
  const urlMaxPrice = searchParams.get("max_price") ?? "";
  const urlSearch = searchParams.get("search") ?? "";
  const urlOrdering = parseOrdering(searchParams.get("ordering"));
  const urlPage = parsePage(searchParams.get("page"));

  const [searchInput, setSearchInput] = useState(urlSearch);
  const [draftCategory, setDraftCategory] = useState(urlCategory);
  const [draftMinPrice, setDraftMinPrice] = useState(urlMinPrice);
  const [draftMaxPrice, setDraftMaxPrice] = useState(urlMaxPrice);

  useEffect(() => {
    setSearchInput(urlSearch);
  }, [urlSearch]);

  useEffect(() => {
    setDraftCategory(urlCategory);
    setDraftMinPrice(urlMinPrice);
    setDraftMaxPrice(urlMaxPrice);
  }, [urlCategory, urlMinPrice, urlMaxPrice]);

  const searchId = useId();
  const sortId = useId();
  const filterPopoverId = useId();
  const filterTitleId = useId();
  const categorySelectId = useId();
  const minPriceId = useId();
  const minPriceHintId = useId();
  const maxPriceId = useId();
  const maxPriceHintId = useId();

  const filterDialogRef = useRef<HTMLDialogElement | null>(null);
  const isFilterDrawerOpen = useUiStore((state) => state.isFilterDrawerOpen);
  const setFilterDrawerOpen = useUiStore((state) => state.setFilterDrawerOpen);

  const categoriesQuery = useCategories();
  const productsQuery = useProducts({
    category: urlCategory,
    min_price: urlMinPrice,
    max_price: urlMaxPrice,
    search: urlSearch,
    ordering: urlOrdering,
    page: urlPage,
  });

  const updateUrlParams = useCallback(
    (updates: Record<string, string | null>, resetPage = true) => {
      const next = new URLSearchParams(searchParams);
      for (const [key, value] of Object.entries(updates)) {
        const trimmed = value?.trim() ?? "";
        if (!trimmed) {
          next.delete(key);
        } else {
          next.set(key, trimmed);
        }
      }
      if (resetPage) {
        next.delete("page");
      }
      setSearchParams(next);
    },
    [searchParams, setSearchParams]
  );

  const applySearch = useCallback(() => {
    updateUrlParams({ search: searchInput }, true);
  }, [searchInput, updateUrlParams]);

  const handleSearchFormSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    applySearch();
  };

  const imeSearchHandlers = useImeSafeEnter<HTMLInputElement>((event) => {
    event.preventDefault();
    applySearch();
  });

  const openFilterPopover = () => {
    setFilterDrawerOpen(true);
    const dialog = filterDialogRef.current;
    if (dialog && typeof dialog.showPopover === "function") {
      try {
        dialog.showPopover();
      } catch {
        // Already open or unsupported in headless test DOM
      }
    }
  };

  const closeFilterPopover = () => {
    setFilterDrawerOpen(false);
    const dialog = filterDialogRef.current;
    if (dialog && typeof dialog.hidePopover === "function") {
      try {
        dialog.hidePopover();
      } catch {
        // Already closed or unsupported in headless test DOM
      }
    }
  };

  const handleApplyDrawerFilters = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    updateUrlParams(
      {
        category: draftCategory,
        min_price: draftMinPrice,
        max_price: draftMaxPrice,
      },
      true
    );
    closeFilterPopover();
  };

  const handleClearAllFilters = () => {
    setSearchInput("");
    setDraftCategory("");
    setDraftMinPrice("");
    setDraftMaxPrice("");
    setSearchParams(new URLSearchParams());
    closeFilterPopover();
  };

  const hasActiveFilters = Boolean(
    urlCategory || urlMinPrice || urlMaxPrice || urlSearch
  );

  const totalCount = productsQuery.data?.count ?? 0;
  const totalPages = Math.max(1, Math.ceil(totalCount / PAGE_SIZE));
  const products = productsQuery.data?.results ?? [];

  return (
    <div className="container">
      <div className="section-header">
        <div>
          <h1 className="section-title" style={{ fontSize: "1.875rem" }}>
            Shop All Products
          </h1>
          <p style={{ margin: "0.25rem 0 0", color: "var(--text-secondary)" }}>
            Filter by category, INR price range, or keyword.
          </p>
        </div>
      </div>

      <div className="catalog-toolbar">
        <form
          className="search-form"
          role="search"
          onSubmit={handleSearchFormSubmit}
        >
          <div className="field-group search-field-wrap">
            <label htmlFor={searchId} className="field-label">
              Search catalog
            </label>
            <input
              id={searchId}
              type="search"
              className="field-input"
              placeholder="Search shirts, sneakers, bags..."
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              onCompositionEnd={imeSearchHandlers.onCompositionEnd}
              onKeyDown={imeSearchHandlers.onKeyDown}
            />
          </div>
          <button type="submit" className="btn btn-primary btn-sm" style={{ minHeight: "44px" }}>
            Search
          </button>
        </form>

        <div className="toolbar-controls">
          <div className="field-group">
            <label htmlFor={sortId} className="field-label">
              Sort by
            </label>
            <select
              id={sortId}
              className="field-select"
              value={urlOrdering}
              onChange={(e) =>
                updateUrlParams({ ordering: e.target.value }, true)
              }
            >
              <option value="-created_at">Newest Arrivals</option>
              <option value="base_price">Price: Low to High</option>
              <option value="-base_price">Price: High to Low</option>
            </select>
          </div>

          <button
            type="button"
            className="btn btn-outline btn-sm"
            style={{ minHeight: "44px" }}
            popoverTarget={filterPopoverId}
            aria-expanded={isFilterDrawerOpen}
            onClick={openFilterPopover}
          >
            Filters
          </button>
        </div>
      </div>

      {/* Native <dialog popover> non-modal filter drawer */}
      <dialog
        ref={filterDialogRef}
        id={filterPopoverId}
        popover="auto"
        open={isFilterDrawerOpen || undefined}
        className="filter-popover"
        aria-labelledby={filterTitleId}
        onToggle={(event) => {
          const nextState = (event.nativeEvent as ToggleEvent).newState;
          if (nextState === "open" || nextState === "closed") {
            setFilterDrawerOpen(nextState === "open");
          }
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: "1.25rem",
          }}
        >
          <h2 id={filterTitleId} style={{ margin: 0, fontSize: "1.25rem" }}>
            Filter Products
          </h2>
          <button
            type="button"
            className="btn btn-outline btn-sm"
            onClick={closeFilterPopover}
          >
            Close
          </button>
        </div>

        <form
          onSubmit={handleApplyDrawerFilters}
          style={{ display: "flex", flexDirection: "column", gap: "1.1rem" }}
        >
          <div className="field-group">
            <label htmlFor={categorySelectId} className="field-label">
              Category
            </label>
            <select
              id={categorySelectId}
              className="field-select"
              value={draftCategory}
              onChange={(e) => setDraftCategory(e.target.value)}
            >
              <option value="">All Categories</option>
              {(categoriesQuery.data ?? []).map((cat) => (
                <option key={cat.id} value={cat.slug}>
                  {cat.name}
                </option>
              ))}
            </select>
          </div>

          <div className="field-group">
            <label htmlFor={minPriceId} className="field-label">
              Minimum Price (INR)
            </label>
            <p id={minPriceHintId} className="field-hint">
              Enter amount in ₹ (for example, 499)
            </p>
            <input
              id={minPriceId}
              type="text"
              inputMode="decimal"
              aria-describedby={minPriceHintId}
              className="field-input"
              value={draftMinPrice}
              onChange={(e) => setDraftMinPrice(e.target.value)}
            />
          </div>

          <div className="field-group">
            <label htmlFor={maxPriceId} className="field-label">
              Maximum Price (INR)
            </label>
            <p id={maxPriceHintId} className="field-hint">
              Enter amount in ₹ (for example, 4999)
            </p>
            <input
              id={maxPriceId}
              type="text"
              inputMode="decimal"
              aria-describedby={maxPriceHintId}
              className="field-input"
              value={draftMaxPrice}
              onChange={(e) => setDraftMaxPrice(e.target.value)}
            />
          </div>

          <div style={{ display: "flex", gap: "0.75rem", marginTop: "0.5rem" }}>
            <button type="submit" className="btn btn-primary" style={{ flex: 1 }}>
              Apply Filters
            </button>
            <button
              type="button"
              className="btn btn-outline"
              onClick={handleClearAllFilters}
            >
              Reset
            </button>
          </div>
        </form>
      </dialog>

      {hasActiveFilters ? (
        <div className="active-filters" aria-label="Active filters">
          {urlCategory ? (
            <button
              type="button"
              className="filter-chip"
              onClick={() => updateUrlParams({ category: null }, true)}
            >
              Category: {urlCategory} &times;
            </button>
          ) : null}
          {urlMinPrice ? (
            <button
              type="button"
              className="filter-chip"
              onClick={() => updateUrlParams({ min_price: null }, true)}
            >
              Min: {formatINR(urlMinPrice)} &times;
            </button>
          ) : null}
          {urlMaxPrice ? (
            <button
              type="button"
              className="filter-chip"
              onClick={() => updateUrlParams({ max_price: null }, true)}
            >
              Max: {formatINR(urlMaxPrice)} &times;
            </button>
          ) : null}
          {urlSearch ? (
            <button
              type="button"
              className="filter-chip"
              onClick={() => {
                setSearchInput("");
                updateUrlParams({ search: null }, true);
              }}
            >
              Search: &ldquo;{urlSearch}&rdquo; &times;
            </button>
          ) : null}
          <button
            type="button"
            className="btn btn-outline btn-sm"
            onClick={handleClearAllFilters}
          >
            Clear All
          </button>
        </div>
      ) : null}

      {productsQuery.isLoading ? (
        <div className="state-panel" role="status" aria-live="polite">
          Loading catalog products...
        </div>
      ) : productsQuery.isError ? (
        <div className="state-panel" role="alert">
          <p style={{ marginTop: 0 }}>
            {extractApiError(productsQuery.error, "Unable to load products.").message}
          </p>
          <button
            type="button"
            className="btn btn-outline btn-sm"
            onClick={() => void productsQuery.refetch()}
          >
            Retry
          </button>
        </div>
      ) : products.length === 0 ? (
        <div className="state-panel">
          <h2 style={{ marginTop: 0, fontSize: "1.2rem" }}>No matching products found</h2>
          <p style={{ color: "var(--text-secondary)" }}>
            Try adjusting your price range, category, or search keywords.
          </p>
          {hasActiveFilters ? (
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={handleClearAllFilters}
            >
              Clear Filters
            </button>
          ) : null}
        </div>
      ) : (
        <>
          <p
            style={{
              margin: "0 0 1rem",
              fontSize: "0.875rem",
              color: "var(--text-muted)",
            }}
          >
            Showing {products.length} of {totalCount} product
            {totalCount === 1 ? "" : "s"}
          </p>

          <div className="catalog-grid">
            {products.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>

          {totalPages > 1 ? (
            <nav className="pagination-bar" aria-label="Catalog pagination">
              <button
                type="button"
                className="btn btn-outline btn-sm"
                disabled={!productsQuery.data?.previous || urlPage <= 1}
                onClick={() =>
                  updateUrlParams(
                    { page: urlPage - 1 <= 1 ? null : String(urlPage - 1) },
                    false
                  )
                }
              >
                Previous
              </button>
              <span style={{ fontSize: "0.9rem", fontWeight: 600 }}>
                Page {urlPage} of {totalPages}
              </span>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                disabled={!productsQuery.data?.next || urlPage >= totalPages}
                onClick={() =>
                  updateUrlParams({ page: String(urlPage + 1) }, false)
                }
              >
                Next
              </button>
            </nav>
          ) : null}
        </>
      )}
    </div>
  );
}
