import { cache } from "react";
import { cookies, headers } from "next/headers";
import { CIASTECZKO_SESJI, konta, type Sesja } from "./konta";

/** Sesja bieżącego żądania — jedno pytanie do usługi kont na całe drzewo. */
export const sesja = cache(async (): Promise<Sesja> => {
  const token = (await cookies()).get(CIASTECZKO_SESJI)?.value;
  if (!token) return { ok: true, zalogowany: false };
  const odp = await konta<{ zalogowany: boolean; uzytkownik?: never; dostep?: never }>("/sesja", { sesja: token });
  return odp as Sesja;
});

export async function tokenSesji(): Promise<string | undefined> {
  return (await cookies()).get(CIASTECZKO_SESJI)?.value;
}

export async function adresKlienta(): Promise<string> {
  const h = await headers();
  return h.get("x-real-ip") || (h.get("x-forwarded-for") || "").split(",")[0].trim() || "nieznany";
}
