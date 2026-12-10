import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../lib/api";
import { useAuthStore } from "../stores/authStore";
import type { SaveAddressRequestDTO, SavedAddressDTO } from "../types/api";

export const ADDRESSES_QUERY_KEY = ["auth", "addresses"] as const;

export function useAddresses() {
  const accessToken = useAuthStore((state) => state.accessToken);
  return useQuery({
    queryKey: ADDRESSES_QUERY_KEY,
    queryFn: async (): Promise<SavedAddressDTO[]> => {
      const { data } = await api.get<SavedAddressDTO[]>("/api/auth/addresses/");
      return data;
    },
    enabled: Boolean(accessToken),
  });
}

export function useCreateAddress() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (
      payload: SaveAddressRequestDTO
    ): Promise<SavedAddressDTO> => {
      const { data } = await api.post<SavedAddressDTO>(
        "/api/auth/addresses/",
        payload
      );
      return data;
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ADDRESSES_QUERY_KEY });
    },
  });
}

export function useUpdateAddress() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      id,
      payload,
    }: {
      id: string;
      payload: Partial<SaveAddressRequestDTO>;
    }): Promise<SavedAddressDTO> => {
      const safeId = encodeURIComponent(id);
      const { data } = await api.patch<SavedAddressDTO>(
        `/api/auth/addresses/${safeId}/`,
        payload
      );
      return data;
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ADDRESSES_QUERY_KEY });
    },
  });
}

export function useDeleteAddress() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string): Promise<void> => {
      const safeId = encodeURIComponent(id);
      await api.delete(`/api/auth/addresses/${safeId}/`);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ADDRESSES_QUERY_KEY });
    },
  });
}
