/**
 * Exact wire-boundary DTOs matching CONTRACTS.md (§3 – §5.6).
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

// §5.5 Store Configuration & Customer Inquiry DTOs
export interface SiteConfigValueItemDTO {
  title: string;
  description: string;
}

export interface SiteConfigAchievementDTO {
  label: string;
  value: string;
}

export type PolicySlug = "privacy" | "terms" | "shipping" | "refund";

export type SiteConfigPoliciesDTO = Record<PolicySlug, string>;

export interface SiteConfigDTO {
  brand_name: string;
  tagline: string;
  short_description: string;
  logo_text: string;
  logo_url: string;
  primary_color: string;
  accent_color: string;
  currency_code: string;
  currency_symbol: string;
  country_name: string;
  hero_eyebrow: string;
  hero_headline: string;
  hero_subtitle: string;
  hero_primary_cta_label: string;
  hero_secondary_cta_label: string;
  about_headline: string;
  about_intro: string;
  about_story: string;
  established_year: number | null;
  founder_name: string;
  founder_role: string;
  founder_quote: string;
  about_mission: string;
  about_vision: string;
  about_values: SiteConfigValueItemDTO[];
  why_choose_us: SiteConfigValueItemDTO[];
  achievements: SiteConfigAchievementDTO[];
  official_email: string;
  support_email: string;
  support_phone: string;
  whatsapp_number: string;
  is_online_only: boolean;
  physical_address: string;
  operating_hours: string;
  support_hours_note: string;
  google_maps_url: string;
  enable_contact_form: boolean;
  social_links: Record<string, string>;
  footer_copyright_name: string;
  footer_note: string;
  show_payment_icons: boolean;
  supported_payment_methods: string[];
  show_author_credit: boolean;
  author_name: string;
  author_url: string;
  author_linkedin_url: string;
  author_code360_url: string;
  seo_title: string;
  seo_description: string;
  shipping_notice: string;
  policies: SiteConfigPoliciesDTO;
  updated_at: string;
}

export interface ContactInquiryPayloadDTO {
  full_name: string;
  email: string;
  phone?: string;
  subject: string;
  message: string;
  website?: string;
}

export interface ContactInquiryResponseDTO {
  id: string;
  message: string;
}

// §5.6 Saved Shipping Address Book DTOs
export interface SavedAddressDTO {
  id: string;
  label: string;
  full_name: string;
  line1: string;
  line2: string;
  city: string;
  state: string;
  postal_code: string;
  country: string;
  phone: string;
  is_default: boolean;
  created_at: string;
  updated_at: string;
}

export interface SaveAddressRequestDTO {
  label?: string;
  full_name: string;
  line1: string;
  line2?: string;
  city: string;
  state: string;
  postal_code: string;
  country: string;
  phone: string;
  is_default?: boolean;
}
