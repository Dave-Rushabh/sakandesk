// The tenant's links, remembered in this browser only. Storage can be full, switched off or
// changed by hand, so every read is checked and every write may fail without harm.
const KEY = "sakandesk.requests";
export interface SavedRequest { token: string; seen: number }

export function readSaved(): SavedRequest[] {
  try {
    const list: unknown = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(list) ? list.filter((x) => typeof x?.token === "string" && typeof x?.seen === "number").slice(0, 10) : [];
  } catch {
    return [];
  }
}

export function writeSaved(list: SavedRequest[]) {
  try {
    localStorage.setItem(KEY, JSON.stringify(list.slice(0, 10)));
  } catch { /* The page still works without it. */ }
}

export const remember = (request: SavedRequest) => writeSaved([request, ...readSaved().filter((x) => x.token !== request.token)]);
export const forget = (token: string) => writeSaved(readSaved().filter((x) => x.token !== token));
