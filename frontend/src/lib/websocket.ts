export function makeWsUrl(baseHttp: string, path: string): string {
  const u = new URL(baseHttp);
  const proto = u.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${u.host}${path}`;
}