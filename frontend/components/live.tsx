"use client";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

const AT_MOST_EVERY = 2000; // Many changes at once cause one reload, not many.
const REST_AFTER = 5 * 60 * 1000; // An open connection costs server time, so forgotten tabs rest.

/**
 * Listens for "changed" and loads the page's data again. EventSource reconnects by itself.
 * A hidden staff tab only gets a dot in its title: loading data would count as activity and
 * keep someone signed in who has left their desk. After five hidden minutes the connection
 * closes, and coming back to the tab opens it again.
 */
export function Live({ url, evenWhenHidden = false }: { url: string; evenWhenHidden?: boolean }) {
  const router = useRouter();
  useEffect(() => {
    let source: EventSource;
    let resting: ReturnType<typeof setTimeout> | undefined;
    let waiting: ReturnType<typeof setTimeout> | undefined;
    let last = 0;
    let missed = false;
    const reload = () => {
      if (document.hidden && !evenWhenHidden) {
        missed = true;
        if (!document.title.startsWith("● ")) document.title = `● ${document.title}`;
        return;
      }
      clearTimeout(waiting);
      waiting = setTimeout(() => { last = Date.now(); router.refresh(); }, Math.max(0, last + AT_MOST_EVERY - Date.now()));
    };
    const connect = () => { source = new EventSource(url); source.onmessage = reload; };
    const back = () => {
      clearTimeout(resting);
      if (document.hidden) { resting = setTimeout(() => source.close(), REST_AFTER); return; }
      if (source.readyState === EventSource.CLOSED) { connect(); missed = true; }
      document.title = document.title.replace(/^● /, "");
      if (missed) { missed = false; reload(); }
    };
    connect();
    document.addEventListener("visibilitychange", back);
    return () => { source.close(); clearTimeout(waiting); clearTimeout(resting); document.removeEventListener("visibilitychange", back); };
  }, [url, evenWhenHidden, router]);
  return null;
}
