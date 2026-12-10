import "../../lib/__tests__/setupStorage";
import "@testing-library/jest-dom/vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AxiosError, type AxiosAdapter, type AxiosResponse } from "axios";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../../App";
import { api } from "../../lib/api";
import { DEFAULT_SITE_CONFIG } from "../../lib/defaultSiteConfig";
import { isImeComposingEnter } from "../../lib/ime";
import { useAuthStore } from "../../stores/authStore";
import { useGuestCartStore } from "../../stores/guestCartStore";
import type {
  CartDTO,
  CategoryDTO,
  PaginatedResponse,
  ProductDetailDTO,
  ProductListItemDTO,
  SiteConfigDTO,
} from "../../types/api";

const MOCK_CATEGORIES: CategoryDTO[] = [
  {
    id: "cat-1",
    name: "Apparel",
    slug: "apparel",
    parent: null,
  },
];

const MOCK_PRODUCTS: PaginatedResponse<ProductListItemDTO> = {
  count: 1,
  next: null,
  previous: null,
  results: [
    {
      id: "prod-1",
      title: "Linen Kurta Shirt",
      slug: "linen-kurta-shirt",
      category: { name: "Apparel", slug: "apparel" },
      base_price: "1999.00",
      primary_image_url:
        "https://res.cloudinary.com/demo/image/upload/v1/kurta.jpg",
      in_stock: true,
    },
  ],
};

const MOCK_PRODUCT_DETAIL: ProductDetailDTO = {
  id: "prod-1",
  title: "Linen Kurta Shirt",
  slug: "linen-kurta-shirt",
  description:
    "Breathable pure linen weave.<script>window.__xss=true</script>\n\nTailored regular fit.",
  category: { id: "cat-1", name: "Apparel", slug: "apparel" },
  base_price: "1999.00",
  primary_image_url:
    "https://res.cloudinary.com/demo/image/upload/v1/kurta.jpg",
  variants: [
    {
      id: "var-m-white",
      sku: "KURTA-WHT-M",
      size: "M",
      color: "White",
      price: "1999.00",
      stock: 6,
    },
    {
      id: "var-l-navy",
      sku: "KURTA-NVY-L",
      size: "L",
      color: "Navy",
      price: "2199.00",
      stock: 0,
    },
  ],
};

function makeOk<T>(
  config: Parameters<AxiosAdapter>[0],
  data: T,
  status = 200
): AxiosResponse<T> {
  return {
    data,
    status,
    statusText: "OK",
    headers: {},
    config,
  };
}

function renderStorefront(initialEntry: string) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[initialEntry]}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("Storefront pages, CWV attributes, IME guard, and guest cart merge", () => {
  const originalAdapter = api.defaults.adapter;

  beforeEach(() => {
    localStorage.clear();
    useAuthStore.setState({
      accessToken: null,
      user: null,
      isBootstrapped: false,
    });
    useGuestCartStore.getState().clearCart();
  });

  afterEach(() => {
    api.defaults.adapter = originalAdapter;
    vi.restoreAllMocks();
  });

  it("renders HomePage hero LCP <picture> with fetchpriority=high and no lazy loading, plus featured catalog", async () => {
    api.defaults.adapter = async (config) => {
      if (config.url === "/api/categories/") {
        return makeOk(config, MOCK_CATEGORIES);
      }
      if (config.url === "/api/products/") {
        return makeOk(config, MOCK_PRODUCTS);
      }
      throw new AxiosError("Not found", "404", config);
    };

    renderStorefront("/");

    const heroImg = screen.getByAltText(
      /SK seasonal collection showcase/i
    );
    expect(heroImg.closest("picture")).not.toBeNull();
    expect(heroImg).toHaveAttribute("fetchpriority", "high");
    expect(heroImg).not.toHaveAttribute("loading", "lazy");
    expect(heroImg).toHaveAttribute("width", "1200");
    expect(heroImg).toHaveAttribute("height", "640");

    expect(await screen.findByText("Linen Kurta Shirt")).toBeInTheDocument();
    const cardImg = screen.getByAltText("Linen Kurta Shirt");
    expect(cardImg).toHaveAttribute("loading", "lazy");
  });

  it("enforces IME-safe Enter guard (<50ms compositionend check) and syncs CatalogPage search params", async () => {
    const seenSearchParams: Array<Record<string, unknown>> = [];

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/categories/") {
        return makeOk(config, MOCK_CATEGORIES);
      }
      if (config.url === "/api/products/") {
        seenSearchParams.push({ ...(config.params ?? {}) });
        return makeOk(config, MOCK_PRODUCTS);
      }
      throw new AxiosError("Not found", "404", config);
    };

    // Direct unit check on <50ms compositionend window and keyCode 229
    const fakeComposingEvt = {
      key: "Enter",
      keyCode: 229,
      nativeEvent: { isComposing: false, keyCode: 229 },
    } as unknown as React.KeyboardEvent<HTMLInputElement>;
    expect(isImeComposingEnter(fakeComposingEvt, 0, 1000)).toBe(true);

    const postCompositionEvt = {
      key: "Enter",
      keyCode: 13,
      nativeEvent: { isComposing: false, keyCode: 13 },
    } as unknown as React.KeyboardEvent<HTMLInputElement>;
    expect(isImeComposingEnter(postCompositionEvt, 1000, 1030)).toBe(true);
    expect(isImeComposingEnter(postCompositionEvt, 1000, 1060)).toBe(false);

    renderStorefront("/shop");
    await screen.findByText("Linen Kurta Shirt");

    const searchInput = screen.getByLabelText(/Search catalog/i);
    fireEvent.change(searchInput, { target: { value: "kurta" } });

    // Composing Enter must NOT trigger search query update
    fireEvent.keyDown(searchInput, {
      key: "Enter",
      isComposing: true,
      keyCode: 229,
    });
    expect(
      seenSearchParams.some((params) => params.search === "kurta")
    ).toBe(false);

    // Non-composing Enter updates URL search param and refetches
    fireEvent.keyDown(searchInput, {
      key: "Enter",
      isComposing: false,
      keyCode: 13,
    });

    await waitFor(() => {
      expect(
        seenSearchParams.some((params) => params.search === "kurta")
      ).toBe(true);
    });
  });

  it("sanitizes PDP description, handles variant stock state, adds to guest cart, and merges on login", async () => {
    const user = userEvent.setup();
    let mergePayloadReceived: unknown = null;

    const mergedServerCart: CartDTO = {
      id: "cart-1",
      updated_at: "2026-12-10T08:00:00Z",
      subtotal_amount: "1999.00",
      items: [
        {
          id: "item-1",
          variant_id: "var-m-white",
          product_title: "Linen Kurta Shirt",
          product_slug: "linen-kurta-shirt",
          primary_image_url: MOCK_PRODUCT_DETAIL.primary_image_url,
          sku: "KURTA-WHT-M",
          size: "M",
          color: "White",
          unit_price: "1999.00",
          available_stock: 6,
          quantity: 1,
          line_total: "1999.00",
        },
      ],
    };

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/products/linen-kurta-shirt/") {
        return makeOk(config, MOCK_PRODUCT_DETAIL);
      }
      if (config.url === "/api/auth/login/") {
        return makeOk(config, {
          access: "login-memory-jwt",
          user: {
            id: "u-1",
            email: "arjun@example.com",
            username: "arjun",
            phone: "",
            is_staff: false,
          },
        });
      }
      if (config.url === "/api/cart/merge/") {
        mergePayloadReceived =
          typeof config.data === "string"
            ? JSON.parse(config.data)
            : config.data;
        return makeOk(config, mergedServerCart);
      }
      if (config.url === "/api/cart/") {
        return makeOk(config, mergedServerCart);
      }
      if (config.url === "/api/coupons/validate/") {
        return makeOk(config, {
          code: "SAVE10",
          discount_type: "PERCENT",
          discount_value: "10.00",
          discount_amount: "199.90",
          total_after_discount: "1799.10",
        });
      }
      if (config.url === "/api/categories/") {
        return makeOk(config, MOCK_CATEGORIES);
      }
      if (config.url === "/api/products/") {
        return makeOk(config, MOCK_PRODUCTS);
      }
      throw new AxiosError("Not found", "404", config);
    };

    renderStorefront("/product/linen-kurta-shirt");

    expect(
      await screen.findByRole("heading", { name: "Linen Kurta Shirt" })
    ).toBeInTheDocument();

    // Script tag stripped cleanly via DOMPurify plain-text sanitizer
    expect(
      screen.getByText("Breathable pure linen weave.")
    ).toBeInTheDocument();
    expect(document.querySelector("script")).toBeNull();

    // Out-of-stock variant disables Add to Cart
    await user.click(screen.getByRole("button", { name: "L" }));
    expect(
      screen.getByRole("button", { name: /Out of Stock/i })
    ).toBeDisabled();

    // Switch back to in-stock size M and add to guest cart
    await user.click(screen.getByRole("button", { name: "M" }));
    await user.click(screen.getByRole("button", { name: /Add to Cart/i }));
    expect(useGuestCartStore.getState().items).toHaveLength(1);
    expect(screen.getByTestId("cart-count-badge")).toHaveTextContent("1");

    // Navigate to Cart, verify guest item & Sign In -> automatic POST /api/cart/merge/
    await user.click(screen.getByRole("link", { name: /View Cart/i }));
    expect(
      await screen.findByRole("heading", { name: /Shopping Cart/i })
    ).toBeInTheDocument();

    await user.click(screen.getByRole("link", { name: /^sign in$/ }));
    const emailField = await screen.findByLabelText(/Email Address/i);
    expect(emailField).toHaveAttribute("autocomplete", "email");
    expect(emailField).toHaveAttribute("spellcheck", "false");

    const passwordField = screen.getByLabelText(/Password/i);
    expect(passwordField).toHaveAttribute("autocomplete", "current-password");

    await user.type(emailField, "arjun@example.com");
    await user.type(passwordField, "StrongPass#2026");
    await user.click(screen.getByRole("button", { name: /^Sign In$/i }));

    await waitFor(() => {
      expect(mergePayloadReceived).toEqual({
        items: [{ variant_id: "var-m-white", quantity: 1 }],
      });
    });

    // Guest cart cleared after merge & authenticated token remains memory-only
    expect(useGuestCartStore.getState().items).toHaveLength(0);
    expect(useAuthStore.getState().accessToken).toBe("login-memory-jwt");

    // Redirected back to /cart (?next=%2Fcart) where coupon preview now works
    const couponInput = await screen.findByLabelText(/Coupon Code Preview/i);
    await user.type(couponInput, "save10");
    await user.click(screen.getByRole("button", { name: /Preview/i }));

    expect(
      await screen.findByText(/Discount Preview \(SAVE10\)/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/1,799\.10/)).toBeInTheDocument();
  });

  it("renders deduplicated PDP gallery thumbnails, switches main photo on thumbnail/prev/next click and variant selection, and stores variant image in guest cart", async () => {
    const user = userEvent.setup();

    const GALLERY_PRODUCT: ProductDetailDTO = {
      id: "prod-gallery-1",
      title: "Studio Ceramic Mug",
      slug: "studio-ceramic-mug",
      description: "Hand-glazed stoneware mug.",
      category: { id: "cat-2", name: "Home", slug: "home" },
      base_price: "799.00",
      primary_image_url: "https://cdn.example.com/mug-main.webp",
      gallery_images: [
        "https://cdn.example.com/mug-main.webp",
        "https://cdn.example.com/mug-side.webp",
        "https://cdn.example.com/mug-detail.webp",
      ],
      variants: [
        {
          id: "var-std-cream",
          sku: "MUG-CRM-STD",
          size: "Standard",
          color: "Cream",
          price: "799.00",
          stock: 8,
          image_url: "https://cdn.example.com/mug-main.webp",
        },
        {
          id: "var-std-sage",
          sku: "MUG-SAG-STD",
          size: "Standard",
          color: "Sage",
          price: "849.00",
          stock: 5,
          image_url: "https://cdn.example.com/mug-sage.webp",
        },
      ],
    };

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/products/studio-ceramic-mug/") {
        return makeOk(config, GALLERY_PRODUCT);
      }
      throw new AxiosError("Not found", "404", config);
    };

    renderStorefront("/product/studio-ceramic-mug");

    expect(
      await screen.findByRole("heading", { name: "Studio Ceramic Mug" })
    ).toBeInTheDocument();

    const mainImg = screen.getByAltText("Studio Ceramic Mug");
    expect(mainImg).toHaveAttribute("src", "https://cdn.example.com/mug-main.webp");
    expect(mainImg).toHaveAttribute("width", "800");
    expect(mainImg).toHaveAttribute("height", "800");
    expect(mainImg).toHaveAttribute("fetchpriority", "high");
    expect(mainImg).not.toHaveAttribute("loading", "lazy");

    // 4 deduplicated photos: mug-main, mug-side, mug-detail, mug-sage
    expect(screen.getByText("1 / 4")).toBeInTheDocument();
    const thumbList = screen.getByRole("list", {
      name: /Product photo thumbnails/i,
    });
    expect(thumbList).toBeInTheDocument();

    const thumb1 = screen.getByRole("button", {
      name: "View product photo 1 of 4",
    });
    const thumb2 = screen.getByRole("button", {
      name: "View product photo 2 of 4",
    });
    expect(thumb1).toHaveAttribute("aria-pressed", "true");
    expect(thumb2).toHaveAttribute("aria-pressed", "false");

    // Click thumbnail 2 -> main image updates
    await user.click(thumb2);
    expect(screen.getByAltText("Studio Ceramic Mug")).toHaveAttribute(
      "src",
      "https://cdn.example.com/mug-side.webp"
    );
    expect(thumb2).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText("2 / 4")).toBeInTheDocument();

    // Click Next -> photo 3
    await user.click(
      screen.getByRole("button", { name: /Next product photo/i })
    );
    expect(screen.getByAltText("Studio Ceramic Mug")).toHaveAttribute(
      "src",
      "https://cdn.example.com/mug-detail.webp"
    );
    expect(screen.getByText("3 / 4")).toBeInTheDocument();

    // Select Sage variant -> automatically switches main photo to variant's image_url
    await user.click(screen.getByRole("button", { name: "Sage" }));
    expect(screen.getByAltText("Studio Ceramic Mug")).toHaveAttribute(
      "src",
      "https://cdn.example.com/mug-sage.webp"
    );
    expect(screen.getByText("4 / 4")).toBeInTheDocument();

    // Add to guest cart -> stores selectedVariant.image_url
    await user.click(screen.getByRole("button", { name: /Add to Cart/i }));
    const guestItems = useGuestCartStore.getState().items;
    expect(guestItems).toHaveLength(1);
    expect(guestItems[0].primary_image_url).toBe(
      "https://cdn.example.com/mug-sage.webp"
    );
  });

  it("renders SK SVG logo home link and global footer attribution with external developer profile links", async () => {
    api.defaults.adapter = async (config) => {
      if (config.url === "/api/categories/") {
        return makeOk(config, MOCK_CATEGORIES);
      }
      if (config.url === "/api/products/") {
        return makeOk(config, MOCK_PRODUCTS);
      }
      throw new AxiosError("Not found", "404", config);
    };

    renderStorefront("/");

    const logoLink = screen.getByRole("link", { name: "SK Home" });
    expect(logoLink).toHaveAttribute("href", "/");
    const logoSvg = logoLink.querySelector("svg");
    expect(logoSvg).not.toBeNull();
    expect(logoSvg).toHaveAttribute("aria-hidden", "true");
    expect(logoSvg).toHaveAttribute("viewBox", "0 0 40 40");

    expect(
      screen.getByText(/SK Store • Verified INR Pricing & Atomic Inventory • Secure Checkout/)
    ).toBeInTheDocument();
    expect(screen.getByText(/Powered by/i)).toBeInTheDocument();

    const portfolioLink = screen.getByRole("link", { name: "ShreyashK" });
    expect(portfolioLink).toHaveAttribute(
      "href",
      "https://shreyashkotian.vercel.app"
    );
    expect(portfolioLink).toHaveAttribute("target", "_blank");
    expect(portfolioLink).toHaveAttribute("rel", "noopener noreferrer");

    const linkedInLink = screen.getByRole("link", { name: "LinkedIn" });
    expect(linkedInLink).toHaveAttribute(
      "href",
      "https://www.linkedin.com/in/shreyashkotian"
    );
    expect(linkedInLink).toHaveAttribute("target", "_blank");
    expect(linkedInLink).toHaveAttribute("rel", "noopener noreferrer");
    expect(linkedInLink.querySelector("svg")).not.toBeNull();

    const code360Link = screen.getByRole("link", { name: "Code360" });
    expect(code360Link).toHaveAttribute(
      "href",
      "https://www.naukri.com/code360/profile/9a5d3fa0-9066-49ff-bafb-f97b25cacc33"
    );
    expect(code360Link).toHaveAttribute("target", "_blank");
    expect(code360Link).toHaveAttribute("rel", "noopener noreferrer");
    expect(code360Link.querySelector("svg")).not.toBeNull();
  });

  it("renders /about hiding empty founder/achievements by default and updates dynamically from /api/site-config/", async () => {
    api.defaults.adapter = async (config) => {
      throw new AxiosError("Not found", "404", config);
    };

    const firstRender = renderStorefront("/about");

    expect(
      await screen.findByRole("heading", {
        name: DEFAULT_SITE_CONFIG.about_headline,
      })
    ).toBeInTheDocument();
    expect(screen.getByText(DEFAULT_SITE_CONFIG.about_intro)).toBeInTheDocument();
    expect(screen.getByText(DEFAULT_SITE_CONFIG.about_mission)).toBeInTheDocument();
    expect(screen.getByText(DEFAULT_SITE_CONFIG.about_vision)).toBeInTheDocument();
    const mainContent = screen.getByRole("main");
    expect(
      within(mainContent).getByRole("link", { name: /Explore Catalog/i })
    ).toHaveAttribute("href", "/shop");
    expect(
      within(mainContent).getByRole("link", { name: /Contact Us/i })
    ).toHaveAttribute("href", "/contact");

    expect(
      screen.queryByRole("heading", { name: /Leadership & Founder Note/i })
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("heading", { name: /Milestones & Highlights/i })
    ).not.toBeInTheDocument();
    expect(screen.queryByText(/Established/i)).not.toBeInTheDocument();

    firstRender.unmount();

    const customConfig: SiteConfigDTO = {
      ...DEFAULT_SITE_CONFIG,
      brand_name: "Aura Craft",
      logo_text: "AC",
      primary_color: "#112233",
      accent_color: "#445566",
      seo_title: "Aura Craft — Store",
      about_headline: "Built in Jaipur for everyday utility.",
      established_year: 2021,
      founder_name: "Ananya Rao",
      founder_role: "Founder & Creative Director",
      founder_quote: "Good design should outlast seasons.",
      achievements: [{ label: "Orders Shipped", value: "25,000+" }],
    };

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/site-config/") {
        return makeOk(config, customConfig);
      }
      throw new AxiosError("Not found", "404", config);
    };

    renderStorefront("/about");

    expect(
      await screen.findByRole("heading", {
        name: "Built in Jaipur for everyday utility.",
      })
    ).toBeInTheDocument();
    expect(screen.getByText("Established 2021")).toBeInTheDocument();
    expect(screen.getByText("Ananya Rao")).toBeInTheDocument();
    expect(screen.getByText(/Good design should outlast seasons\./)).toBeInTheDocument();
    expect(screen.getByText("25,000+")).toBeInTheDocument();
    expect(screen.getByText("Orders Shipped")).toBeInTheDocument();

    await waitFor(() => {
      expect(document.title).toBe("Aura Craft — Store");
      expect(
        document.documentElement.style.getPropertyValue("--brand-primary")
      ).toBe("#112233");
      expect(
        document.documentElement.style.getPropertyValue("--brand-accent")
      ).toBe("#445566");
    });
  });

  it("renders /contact, hides physical address when is_online_only=true, shows it when false, and submits POST /api/contact/", async () => {
    const user = userEvent.setup();
    let submittedPayload: unknown = null;

    const onlineOnlyConfig: SiteConfigDTO = {
      ...DEFAULT_SITE_CONFIG,
      support_email: "care@skstore.in",
      support_phone: "+91 98765 43210",
      whatsapp_number: "+91 98765 43210",
      is_online_only: true,
      physical_address: "Hidden Warehouse 99, Mumbai",
      google_maps_url: "https://maps.google.com/?q=mumbai",
      enable_contact_form: true,
    };

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/site-config/") {
        return makeOk(config, onlineOnlyConfig);
      }
      if (config.url === "/api/contact/") {
        submittedPayload =
          typeof config.data === "string"
            ? JSON.parse(config.data)
            : config.data;
        return makeOk(
          config,
          { id: "inq-1", message: "Thanks! Our support team will reply soon." },
          201
        );
      }
      throw new AxiosError("Not found", "404", config);
    };

    const onlineRender = renderStorefront("/contact");

    expect(
      await screen.findByRole("link", { name: "Chat on WhatsApp" })
    ).toHaveAttribute("href", "https://wa.me/919876543210");
    expect(screen.queryByText("Hidden Warehouse 99, Mumbai")).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: /View on Google Maps/i })
    ).not.toBeInTheDocument();

    const honeypotInput = document.querySelector(
      'input[name="website"]'
    ) as HTMLInputElement | null;
    expect(honeypotInput).not.toBeNull();
    expect(honeypotInput).toHaveAttribute("tabindex", "-1");
    expect(honeypotInput?.closest("[aria-hidden='true']")).not.toBeNull();

    await user.type(screen.getByLabelText(/Full Name/i), "Riya Sharma");
    await user.type(screen.getByLabelText(/Email Address/i), "riya@example.com");
    await user.type(screen.getByLabelText(/Phone Number/i), "+919811122233");
    await user.type(screen.getByLabelText(/Subject/i), "Order delivery timing");
    await user.type(
      screen.getByRole("textbox", { name: /^Message$/i }),
      "Could you share an update on order #1024?"
    );
    await user.click(screen.getByRole("button", { name: /Send Inquiry/i }));

    expect(
      await screen.findByText("Thanks! Our support team will reply soon.")
    ).toBeInTheDocument();
    expect(submittedPayload).toEqual({
      full_name: "Riya Sharma",
      email: "riya@example.com",
      phone: "+919811122233",
      subject: "Order delivery timing",
      message: "Could you share an update on order #1024?",
      website: "",
    });

    onlineRender.unmount();

    const retailConfig: SiteConfigDTO = {
      ...onlineOnlyConfig,
      is_online_only: false,
      physical_address: "221B MG Road, Bengaluru",
      google_maps_url: "https://maps.google.com/?q=bengaluru",
    };

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/site-config/") {
        return makeOk(config, retailConfig);
      }
      throw new AxiosError("Not found", "404", config);
    };

    renderStorefront("/contact");

    expect(
      await screen.findAllByText("221B MG Road, Bengaluru")
    ).not.toHaveLength(0);
    expect(
      screen.getByRole("link", { name: /View on Google Maps/i })
    ).toHaveAttribute("href", "https://maps.google.com/?q=bengaluru");
  });

  it("renders only valid https:// store social_links in footer and renders /policies/privacy safely", async () => {
    const customConfig: SiteConfigDTO = {
      ...DEFAULT_SITE_CONFIG,
      social_links: {
        instagram: "https://instagram.com/skstore",
        facebook: "",
        twitter: "javascript:alert(1)",
        youtube: "http://insecure.example.com/sk",
      },
      policies: {
        ...DEFAULT_SITE_CONFIG.policies,
        privacy:
          "We only collect data needed for fulfillment.<script>window.__xss=1</script>\n\nContact support anytime to delete your data.",
      },
    };

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/site-config/") {
        return makeOk(config, customConfig);
      }
      throw new AxiosError("Not found", "404", config);
    };

    renderStorefront("/policies/privacy");

    expect(
      await screen.findByRole("heading", { name: "Privacy Policy" })
    ).toBeInTheDocument();
    expect(screen.getByText(/Starter Template Notice:/i)).toBeInTheDocument();
    expect(
      await screen.findByText("We only collect data needed for fulfillment.")
    ).toBeInTheDocument();
    expect(
      screen.getByText("Contact support anytime to delete your data.")
    ).toBeInTheDocument();
    expect(document.querySelector("script")).toBeNull();

    const instaLink = screen.getByRole("link", { name: "Instagram" });
    expect(instaLink).toHaveAttribute("href", "https://instagram.com/skstore");
    expect(instaLink).toHaveAttribute("target", "_blank");
    expect(instaLink).toHaveAttribute("rel", "noopener noreferrer");

    expect(screen.queryByRole("link", { name: "Facebook" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Twitter/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "YouTube" })).not.toBeInTheDocument();
    expect(
      screen.getByText(new RegExp(`© ${new Date().getFullYear()} SK Store`))
    ).toBeInTheDocument();
  });
});
