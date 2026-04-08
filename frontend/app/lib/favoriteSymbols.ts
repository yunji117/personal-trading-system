export const FAVORITE_SYMBOLS_STORAGE_KEY = "order-history.favorite-symbols";
export const FAVORITE_SYMBOL_NAMES_STORAGE_KEY = "order-history.favorite-symbol-names";

export function normalizeFavoriteSymbol(value: string): string {
  return value.trim().toUpperCase();
}

export function parseFavoriteSymbols(raw: string | null): string[] {
  if (!raw) {
    return [];
  }

  try {
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) {
      return [];
    }

    const normalized = parsed
      .filter((item): item is string => typeof item === "string")
      .map((item) => normalizeFavoriteSymbol(item))
      .filter((item) => item.length > 0);

    return Array.from(new Set(normalized));
  } catch {
    return [];
  }
}

export function normalizeFavoriteName(value: string): string {
  return value.trim();
}

export function parseFavoriteSymbolNames(raw: string | null): Record<string, string> {
  if (!raw) {
    return {};
  }

  try {
    const parsed: unknown = JSON.parse(raw);
    if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) {
      return {};
    }

    const entries = Object.entries(parsed as Record<string, unknown>)
      .filter(([, value]) => typeof value === "string")
      .map(([symbol, name]) => [normalizeFavoriteSymbol(symbol), normalizeFavoriteName(name as string)] as const)
      .filter(([symbol, name]) => symbol.length > 0 && name.length > 0);

    return Object.fromEntries(entries);
  } catch {
    return {};
  }
}
