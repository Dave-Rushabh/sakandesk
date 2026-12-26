"use client";
import { useEffect, useRef, useState } from "react";
import { dictionaries, type Locale } from "@/lib/i18n";
import { remember } from "@/lib/saved-requests";

/** Remembers the link on this device, and says when the team has written something new. */
export function ReplyNotice({ token, lastReply, locale }: { token: string; lastReply: number; locale: Locale }) {
  const { toast } = dictionaries[locale].track;
  const previous = useRef(lastReply);
  const [isNew, setIsNew] = useState(false);
  useEffect(() => {
    if (lastReply > previous.current) {
      setIsNew(true);
      document.title = `● ${toast}`; // Visible on the tab, even when another one is open.
    }
    previous.current = lastReply;
    remember({ token, seen: lastReply });
  }, [lastReply, token, toast]);
  return <div aria-live="polite">{isNew && <a className="toast" href="#chat" onClick={() => setIsNew(false)}>{toast}</a>}</div>;
}

export function CopyLink({ locale }: { locale: Locale }) {
  const { copy, copied } = dictionaries[locale].track;
  const [done, setDone] = useState(false);
  return (
    <button type="button" className="button" onClick={async () => {
      await navigator.clipboard.writeText(location.origin + location.pathname).then(() => setDone(true), () => {});
    }}>
      <span aria-live="polite">{done ? copied : copy}</span>
    </button>
  );
}
