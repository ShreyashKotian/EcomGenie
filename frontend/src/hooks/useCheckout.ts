import { useMutation } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { CheckoutRequestDTO, CheckoutResponseDTO } from "../types/api";

export interface SubmitCheckoutVariables {
  payload: CheckoutRequestDTO;
  idempotencyKey: string;
}

export function useCheckout() {
  return useMutation({
    mutationFn: async ({
      payload,
      idempotencyKey,
    }: SubmitCheckoutVariables): Promise<CheckoutResponseDTO> => {
      const { data } = await api.post<CheckoutResponseDTO>(
        "/api/checkout/",
        payload,
        {
          headers: {
            "Idempotency-Key": idempotencyKey,
          },
        }
      );
      return data;
    },
  });
}
