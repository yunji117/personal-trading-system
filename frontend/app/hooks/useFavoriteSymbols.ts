import { useCallback, useEffect, useMemo, useState } from "react";

import {
  FAVORITE_SYMBOL_NAMES_STORAGE_KEY,
  FAVORITE_SYMBOLS_STORAGE_KEY,
  normalizeFavoriteSymbol,
  normalizeFavoriteName,
  parseFavoriteSymbolNames,
  parseFavoriteSymbols,
} from "../lib/favoriteSymbols";

export function useFavoriteSymbols() {
  const [favoriteSymbols, setFavoriteSymbols] = useState<string[]>([]);
  const [favoriteSymbolNames, setFavoriteSymbolNames] = useState<Record<string, string>>({});
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const storedSymbols = window.localStorage.getItem(FAVORITE_SYMBOLS_STORAGE_KEY);
    const storedNames = window.localStorage.getItem(FAVORITE_SYMBOL_NAMES_STORAGE_KEY);
    setFavoriteSymbols(parseFavoriteSymbols(storedSymbols));
    setFavoriteSymbolNames(parseFavoriteSymbolNames(storedNames));
    setReady(true);
  }, []);

  useEffect(() => {
    if (!ready) {
      return;
    }

    window.localStorage.setItem(FAVORITE_SYMBOLS_STORAGE_KEY, JSON.stringify(favoriteSymbols));
    window.localStorage.setItem(FAVORITE_SYMBOL_NAMES_STORAGE_KEY, JSON.stringify(favoriteSymbolNames));
  }, [favoriteSymbols, favoriteSymbolNames, ready]);

  const favoriteSymbolSet = useMemo(() => new Set(favoriteSymbols), [favoriteSymbols]);

  const toggleFavoriteSymbol = useCallback((symbol: string, name?: string) => {
    const normalized = normalizeFavoriteSymbol(symbol);
    if (!normalized) {
      return;
    }

    const normalizedName = name ? normalizeFavoriteName(name) : "";

    setFavoriteSymbols((previous) => {
      if (previous.includes(normalized)) {
        return previous.filter((item) => item !== normalized);
      }
      return [...previous, normalized];
    });

    setFavoriteSymbolNames((previous) => {
      if (favoriteSymbolSet.has(normalized)) {
        if (!(normalized in previous)) {
          return previous;
        }
        const next = { ...previous };
        delete next[normalized];
        return next;
      }

      if (!normalizedName) {
        return previous;
      }

      if (previous[normalized] === normalizedName) {
        return previous;
      }

      return {
        ...previous,
        [normalized]: normalizedName,
      };
    });
  }, [favoriteSymbolSet]);

  const removeFavoriteSymbol = useCallback((symbol: string) => {
    const normalized = normalizeFavoriteSymbol(symbol);
    if (!normalized) {
      return;
    }

    setFavoriteSymbols((previous) => previous.filter((item) => item !== normalized));
    setFavoriteSymbolNames((previous) => {
      if (!(normalized in previous)) {
        return previous;
      }
      const next = { ...previous };
      delete next[normalized];
      return next;
    });
  }, []);

  const clearFavoriteSymbols = useCallback(() => {
    setFavoriteSymbols([]);
    setFavoriteSymbolNames({});
  }, []);

  const setFavoriteSymbolName = useCallback((symbol: string, name: string) => {
    const normalizedSymbol = normalizeFavoriteSymbol(symbol);
    const normalizedName = normalizeFavoriteName(name);
    if (!normalizedSymbol || !normalizedName) {
      return;
    }

    setFavoriteSymbolNames((previous) => {
      if (previous[normalizedSymbol] === normalizedName) {
        return previous;
      }
      return {
        ...previous,
        [normalizedSymbol]: normalizedName,
      };
    });
  }, []);

  return {
    favoriteSymbols,
    favoriteSymbolSet,
    favoriteSymbolNames,
    toggleFavoriteSymbol,
    removeFavoriteSymbol,
    clearFavoriteSymbols,
    setFavoriteSymbolName,
  };
}
