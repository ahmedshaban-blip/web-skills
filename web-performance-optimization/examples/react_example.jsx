// The three React shapes an audit most often asks for.
import { lazy, Suspense, useEffect, useState } from "react";

// 1. A route-level or on-demand split instead of one bundle (J2).
const Editor = lazy(() => import("./Editor"));

export function Page() {
  return (
    <Suspense fallback={<p>Loading the editor</p>}>
      <Editor />
    </Suspense>
  );
}

// 2. An effect that fetches: cancelled on unmount, cleaned up, one request per input (A2, A8, M6).
export function useItems(id) {
  const [state, setState] = useState({ loading: true, items: [] });

  useEffect(() => {
    const controller = new AbortController();
    let alive = true;

    fetch(`/api/items?id=${id}`, { signal: controller.signal })
      .then((response) => response.json())
      .then((items) => {
        if (alive) setState({ loading: false, items });
      })
      .catch(() => {
        if (alive) setState({ loading: false, items: [] });
      });

    return () => {
      alive = false;
      controller.abort();
    };
  }, [id]);

  return state;
}

// 3. Stable list identity, so adding a row does not rebuild the list (F11).
export function Items({ items }) {
  return items.map((item) => <Row key={item.id} item={item} />);
}
