import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import type {
  CategoryDTO,
  PaginatedResponse,
  ProductDetailDTO,
  ProductFilterParams,
  ProductListItemDTO,
} from "../types/api";

export function normalizeProductFilters(
  filters: ProductFilterParams = {}
): Record<string, string | number> {
  const params: Record<string, string | number> = {};
  if (filters.category?.trim()) params.category = filters.category.trim();
  if (filters.min_price?.trim()) params.min_price = filters.min_price.trim();
  if (filters.max_price?.trim()) params.max_price = filters.max_price.trim();
  if (filters.search?.trim()) params.search = filters.search.trim();
  if (filters.ordering) params.ordering = filters.ordering;
  if (filters.page && filters.page > 1) params.page = filters.page;
  return params;
}

export function useCategories() {
  return useQuery({
    queryKey: ["categories"],
    queryFn: async (): Promise<CategoryDTO[]> => {
      const { data } = await api.get<CategoryDTO[]>("/api/categories/");
      return data;
    },
    staleTime: 60_000,
  });
}

export function useProducts(filters: ProductFilterParams = {}) {
  const params = normalizeProductFilters(filters);
  return useQuery({
    queryKey: ["products", params],
    queryFn: async (): Promise<PaginatedResponse<ProductListItemDTO>> => {
      const { data } = await api.get<PaginatedResponse<ProductListItemDTO>>(
        "/api/products/",
        { params }
      );
      return data;
    },
  });
}

export function useProduct(slug: string | undefined) {
  return useQuery({
    queryKey: ["product", slug],
    queryFn: async (): Promise<ProductDetailDTO> => {
      const safeSlug = encodeURIComponent(slug ?? "");
      const { data } = await api.get<ProductDetailDTO>(`/api/products/${safeSlug}/`);
      return data;
    },
    enabled: Boolean(slug),
  });
}
