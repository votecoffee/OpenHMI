import React, { createContext, useContext, useEffect, useRef, useState } from 'react';

// Presentation numbers only. Never retain tag values, edit proposals or actions.
const GridPages = createContext(null);
const LIMIT = 256;
const read = (cache, id, signature) => {
  const item = cache?.get(id);
  return item?.signature === signature ? item.page : 0;
};

export function GridPageScope({ children }) {
  const pages = useRef(new Map());
  return <GridPages.Provider value={pages.current}>{children}</GridPages.Provider>;
}

export function useGridPage(id, signature) {
  const cache = useContext(GridPages);
  const [view, setView] = useState(() => ({ id, signature, page: read(cache, id, signature) }));
  const page = view.id === id && view.signature === signature ? view.page : read(cache, id, signature);
  useEffect(() => {
    if (cache?.has(id) && cache.get(id).signature !== signature) cache.delete(id);
  }, [cache, id, signature]);
  function select(value) {
    if (!Number.isSafeInteger(value) || value < 0 || value > 199) return;
    setView({ id, signature, page: value });
    if (cache) {
      cache.delete(id); cache.set(id, { signature, page: value });
      if (cache.size > LIMIT) cache.delete(cache.keys().next().value);
    }
  }
  return [page, select];
}
