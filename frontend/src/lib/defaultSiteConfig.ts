import type { SiteConfigDTO } from "../types/api";

/**
 * Default SK storefront configuration fallback used while GET /api/site-config/
 * is loading or unseeded. Contains zero invented founder/achievement claims.
 */
export const DEFAULT_SITE_CONFIG: SiteConfigDTO = {
  brand_name: "SK",
  tagline: "Modern Essentials Store",
  short_description:
    "Thoughtfully crafted apparel, accessories, and daily gear with transparent INR pricing and real-time verified inventory.",
  logo_text: "SK",
  logo_url: "",
  primary_color: "#1e293b",
  accent_color: "#4338ca",
  currency_code: "INR",
  currency_symbol: "₹",
  country_name: "India",
  hero_eyebrow: "New Season Arrival",
  hero_headline: "Modern essentials engineered for everyday comfort.",
  hero_subtitle:
    "Discover thoughtfully crafted apparel, accessories, and daily gear with transparent INR pricing and real-time verified inventory.",
  hero_primary_cta_label: "Shop Collection",
  hero_secondary_cta_label: "View Cart",
  about_headline: "Modern essentials built around clarity, craft, and reliability.",
  about_intro:
    "SK brings together practical wardrobe staples, everyday tech accessories, and home essentials priced transparently in INR.",
  about_story:
    "We believe online shopping should feel straightforward from discovery to delivery. Every product listing reflects live stock availability, and every order is backed by atomic inventory checks and secure payment processing.\n\nOur catalog is curated to prioritize durable construction, clean silhouettes, and dependable everyday utility without unnecessary markups.",
  established_year: null,
  founder_name: "",
  founder_role: "",
  founder_quote: "",
  about_mission:
    "Deliver dependable, well-crafted everyday essentials with honest INR pricing, live inventory accuracy, and friction-free checkout.",
  about_vision:
    "Set the standard for transparent direct-to-consumer commerce across India where product quality and customer trust come first.",
  about_values: [
    {
      title: "Transparent INR Pricing",
      description:
        "Clear pricing and instant discount previews with zero hidden surprises at checkout.",
    },
    {
      title: "Verified Live Inventory",
      description:
        "Real-time stock tracking and atomic checkout reservations prevent overselling.",
    },
    {
      title: "Thoughtful Everyday Utility",
      description:
        "Curated apparel and daily gear designed for comfort, longevity, and clean function.",
    },
  ],
  why_choose_us: [
    {
      title: "Secure Checkout",
      description:
        "Protected payment flows supporting UPI, cards, and trusted Indian payment methods.",
    },
    {
      title: "Fast Order Tracking",
      description:
        "Monitor your order status from confirmation through dispatch in your account.",
    },
    {
      title: "Responsive Support",
      description:
        "Dedicated customer care for sizing guidance, order updates, and post-purchase help.",
    },
  ],
  achievements: [],
  official_email: "support@skstore.in",
  support_email: "support@skstore.in",
  support_phone: "",
  whatsapp_number: "",
  is_online_only: true,
  physical_address: "",
  operating_hours: "Mon–Sat, 10:00 AM – 6:30 PM IST",
  support_hours_note: "We aim to reply to all customer inquiries within 1 business day.",
  google_maps_url: "",
  enable_contact_form: true,
  social_links: {},
  footer_copyright_name: "SK Store",
  footer_note: "SK Store • Verified INR Pricing & Atomic Inventory • Secure Checkout",
  show_payment_icons: true,
  supported_payment_methods: ["UPI", "Cards", "NetBanking", "Wallets"],
  show_author_credit: true,
  author_name: "ShreyashK",
  author_url: "https://shreyashkotian.vercel.app",
  author_linkedin_url: "https://www.linkedin.com/in/shreyashkotian",
  author_code360_url:
    "https://www.naukri.com/code360/profile/9a5d3fa0-9066-49ff-bafb-f97b25cacc33",
  seo_title: "SK — Modern Essentials Store",
  seo_description:
    "SK — Modern essentials, apparel, tech, and home pieces with transparent INR pricing and verified inventory.",
  shipping_notice: "Pan-India shipping with verified order confirmation.",
  policies: {
    privacy:
      "SK respects your privacy and collects only the personal information required to process orders, manage your account, and provide customer support.\n\nWe store order, shipping, and contact details securely and never sell your personal data to third parties. Payment details are processed through PCI-compliant payment partners.\n\nYou may request access, correction, or deletion of your account information by contacting our support team.",
    terms:
      "By accessing and placing an order on SK, you agree to provide accurate contact and delivery details and abide by applicable Indian laws.\n\nAll prices are listed in INR and are subject to stock availability at the time of checkout. Orders are confirmed only upon successful payment verification or applicable 100% promotional discount completion.\n\nWe reserve the right to cancel or refund orders affected by technical pricing errors or verified fraud checks.",
    shipping:
      "Orders are processed after payment confirmation and dispatched via trusted domestic courier partners across India.\n\nEstimated delivery timelines vary by destination pin code and will be shared once your order ships. Please ensure your shipping address and phone number are accurate at checkout to avoid delivery delays.",
    refund:
      "Eligible unused items in original packaging with tags intact may be requested for return or exchange within 7 days of delivery.\n\nOnce a returned item passes quality inspection, approved refunds are initiated back to your original payment method within 5–7 business days. Please contact our support team with your order number to initiate a request.",
  },
  updated_at: "2026-01-01T00:00:00Z",
};
