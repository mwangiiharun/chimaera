import axios from "axios";

const serverBase = process.env.NEXT_PUBLIC_API_URL || "http://chimaera_api:9021";
const browserBase = process.env.NEXT_PUBLIC_API_URL_BROWSER || "http://localhost:9021";
const baseURL = typeof window === "undefined" ? serverBase : browserBase;

export const api = axios.create({
  baseURL,
  timeout: 10000
});

// handy log
if (typeof window === "undefined") {
  console.log("🌐 API baseURL (server):", baseURL);
} else {
  console.log("🌐 API baseURL (browser):", baseURL);
}

export async function logBase() {
  // noop: just to show base on landing for debug
  return baseURL;
}