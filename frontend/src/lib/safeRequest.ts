import type { AxiosResponse } from "axios";

export async function safeRequest<T>(fn: () => Promise<AxiosResponse<T>>): Promise<AxiosResponse<T>> {
  try {
    return await fn();
  } catch (err: any) {
    const msg = err?.response?.data?.detail || err?.message || "Network error";
    console.error("safeRequest error:", msg);
    throw err;
  }
}