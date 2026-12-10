/**
 * Exact wire-boundary DTOs matching CONTRACTS.md (§3 – §5.4).
 * All REST API JSON payloads and query params use snake_case.
 */

export {
  formatINR,
  minorUnitsToDecimalString,
  multiplyDecimalString,
  parseDecimalToMinorUnits,
  sumDecimalStrings,
} from "../lib/format";

// §3.1 Standard Error Envelope
export type ApiErrorCode =
  | "validation_error"
  | "authentication_failed"
  | "permission_denied"
  | "not_found"
  | "conflict"
  | "throttled"
  | "bad_gateway";

export interface ApiErrorDetail {
  code: ApiErrorCode | (string & {});
  message: string;
  fields: Record<string, string[]>;
}

export interface ApiErrorEnvelope {
  error: ApiErrorDetail;
}

// §3.2 Standard Paginated List Envelope (PAGE_SIZE = 20)
export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

// §5.1 Auth & Security DTOs
export interface CsrfResponseDTO {
  csrf_token: string;
}

export interface UserDTO {
  id: string;
  email: string;
  username: string;
  phone: string;
  is_staff: boolean;
}

export interface RegisterRequestDTO {
  email: string;
  username: string;
  password: string;
  phone?: string;
}

export interface LoginRequestDTO {
  email: string;
  password: string;
}

export interface AuthResponseDTO {
  access: string;
  user: UserDTO;
}

export interface TokenRefreshResponseDTO {
  access: string;
}

// §5.2 Catalog DTOs
export interface CategoryDTO {
  id: string;
  name: string;
  slug: string;
  parent: string | null;
}

export interface ProductListCategoryDTO {
  name: string;
  slug: string;
}

export interface ProductListItemDTO {
  id: string;
  title: string;
  slug: string;
  category: ProductListCategoryDTO;
  base_price: string;
  primary_image_url: string;
  in_stock: boolean;
}

export interface ProductDetailCategoryDTO {
  id: string;
  name: string;
  slug: string;
}

export interface ProductVariantDTO {
  id: string;
  sku: string;
  size: string;
  color: string;
  price: string;
  stock: number;
  image_url?: string;
}

export interface ProductDetailDTO {
  id: string;
  title: string;
  slug: string;
  description: string;
  category: ProductDetailCategoryDTO;
  base_price: string;
  primary_image_url: string;
  gallery_images?: string[];
  variants: ProductVariantDTO[];
}

export type ProductOrdering = "base_price" | "-base_price" | "-created_at";

export interface ProductFilterParams {
  category?: string;
  min_price?: string;
  max_price?: string;
  search?: string;
  ordering?: ProductOrdering | "";
  page?: number;
}

// §5.3 Cart & Coupon Preview DTOs
export interface CartItemDTO {
  id: string;
  variant_id: string;
  product_title: string;
  product_slug: string;
  primary_image_url: string;
  sku: string;
  size: string;
  color: string;
  unit_price: string;
  available_stock: number;
  quantity: number;
  line_total: string;
}

export interface CartDTO {
  id: string;
  updated_at: string;
  subtotal_amount: string;
  items: CartItemDTO[];
}

export interface AddCartItemRequestDTO {
  variant_id: string;
  quantity: number;
}

export interface UpdateCartItemRequestDTO {
  quantity: number;
}

export interface GuestCartMergeItemDTO {
  variant_id: string;
  quantity: number;
}

export interface MergeCartRequestDTO {
  items: GuestCartMergeItemDTO[];
}

export interface ValidateCouponRequestDTO {
  code: string;
  subtotal_amount?: string;
}

export type CouponDiscountType = "PERCENT" | "FIXED";

export interface CouponPreviewDTO {
  code: string;
  discount_type: CouponDiscountType;
  discount_value: string;
  discount_amount: string;
  total_after_discount: string;
}

// §5.4 Orders & Checkout Shell DTOs
export type OrderStatus =
  | "PENDING"
  | "PAID"
  | "FAILED"
  | "SHIPPED"
  | "CANCELLED"
  | "REFUNDED";

export interface ShippingAddressDTO {
  full_name: string;
  line1: string;
  line2?: string;
  city: string;
  state: string;
  postal_code: string;
  country: string;
  phone: string;
}

export interface OrderSummaryDTO {
  id: string;
  order_number: string;
  status: OrderStatus;
  total_amount: string;
  currency: string;
  created_at: string;
  expires_at: string;
}

export interface OrderItemDTO {
  id: string;
  variant_id: string;
  sku_snapshot: string;
  title_snapshot: string;
  unit_price_snapshot: string;
  quantity: number;
}

export interface OrderDetailDTO {
  id: string;
  order_number: string;
  status: OrderStatus;
  subtotal_amount: string;
  discount_amount: string;
  total_amount: string;
  currency: string;
  coupon_code: string | null;
  shipping_address: ShippingAddressDTO;
  expires_at: string;
  created_at: string;
  items: OrderItemDTO[];
  payment_status: string | null;
}

export interface CheckoutItemDTO {
  variant_id: string;
  quantity: number;
}

export interface CheckoutRequestDTO {
  shipping_address: ShippingAddressDTO;
  coupon_code?: string;
  items?: CheckoutItemDTO[];
}

export type PaymentProvider = "STRIPE" | "RAZORPAY";

export interface PaymentSessionDTO {
  provider: PaymentProvider;
  provider_order_id: string;
  amount_minor: number;
  currency: string;
  client_secret?: string;
  razorpay_key_id?: string;
}

export interface CheckoutResponseDTO {
  order: OrderDetailDTO;
  payment_session: PaymentSessionDTO | null;
}
