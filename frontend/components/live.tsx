"use client";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

const AT_MOST_EVERY = 2000; // Many changes at once cause one reload, not many.

/**
 * Listens for "changed" and loads the page's data again. EventSource reconnects by itself.
 * A hidden staff tab only gets a dot in its title: loading data would count as activity and
 * keep someone signed in who has left their desk.
 */
export function Live({ url, evenWhenHidden = false }: { url: string; evenWhenHidden?: boolean }) {
  const router = useRouter();
  useEffect(() => {
    const source = new EventSource(url);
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
    const back = () => {
      if (document.hidden) return;
      document.title = document.title.replace(/^● /, "");
      if (missed) { missed = false; reload(); }
    };
    source.onmessage = reload;
    document.addEventListener("visibilitychange", back);
    return () => { source.close(); clearTimeout(waiting); document.removeEventListener("visibilitychange", back); };
  }, [url, evenWhenHidden, router]);
  return null;
}
