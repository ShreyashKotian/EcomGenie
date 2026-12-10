import { useMutation, useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import { DEFAULT_SITE_CONFIG } from "../lib/defaultSiteConfig";
import type {
  ContactInquiryPayloadDTO,
  ContactInquiryResponseDTO,
  SiteConfigDTO,
} from "../types/api";

export const SITE_CONFIG_QUERY_KEY = ["site-config"] as const;

export function useSiteConfig() {
  const query = useQuery({
    queryKey: SITE_CONFIG_QUERY_KEY,
    queryFn: async (): Promise<SiteConfigDTO> => {
      const { data } = await api.get<SiteConfigDTO>("/api/site-config/");
      return data;
    },
    placeholderData: DEFAULT_SITE_CONFIG,
    staleTime: 60_000,
    retry: false,
  });

  const config: SiteConfigDTO = query.data ?? DEFAULT_SITE_CONFIG;

  return {
    ...query,
    config,
  };
}

export function useSubmitContact() {
  return useMutation({
    mutationFn: async (
      payload: ContactInquiryPayloadDTO
    ): Promise<ContactInquiryResponseDTO> => {
      const { data } = await api.post<ContactInquiryResponseDTO>(
        "/api/contact/",
        payload
      );
      return data;
    },
  });
}
