import "server-only";
import { cookies } from "next/headers";

// Scripts can't read this cookie (httpOnly), it is only sent over HTTPS (secure), and other
// sites can't make the browser send it with a form (sameSite).
const secure = process.env.NODE_ENV === "production" && process.env.ALLOW_HTTP_COOKIE !== "true";
const NAME = secure ? "__Host-session" : "session";

export const readSession = async () => (await cookies()).get(NAME)?.value;

export async function saveSession(token: string, maxAge: number) {
  (await cookies()).set(NAME, token, { httpOnly: true, secure, sameSite: "lax", path: "/", maxAge });
}

export async function clearSession() {
  (await cookies()).set(NAME, "", { httpOnly: true, secure, sameSite: "lax", path: "/", maxAge: 0 });
}
