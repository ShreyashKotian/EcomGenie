import { Link } from "react-router";
import { formatINR, type ProductListItemDTO } from "../types/api";
import { ResponsiveImage } from "./ResponsiveImage";

export interface ProductCardProps {
  product: ProductListItemDTO;
}

export function ProductCard({ product }: ProductCardProps) {
  return (
    <article className="product-card">
      <Link to={`/product/${product.slug}`} aria-label={product.title}>
        <div className="product-card-media">
          <ResponsiveImage
            src={product.primary_image_url}
            alt={product.title}
            width={400}
            height={400}
            priority={false}
          />
        </div>
      </Link>
      <div className="product-card-body">
        <div className="product-card-meta">
          <span>{product.category.name}</span>
          <span
            className={`badge ${
              product.in_stock ? "badge-in-stock" : "badge-out-stock"
            }`}
          >
            {product.in_stock ? "In Stock" : "Out of Stock"}
          </span>
        </div>
        <h3 className="product-card-title">
          <Link to={`/product/${product.slug}`}>{product.title}</Link>
        </h3>
        <div className="product-card-price">{formatINR(product.base_price)}</div>
      </div>
    </article>
  );
}
