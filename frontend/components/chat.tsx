import { formatDate, type Locale } from "@/lib/i18n";

export interface Bubble { id: number | string; mine: boolean; who: string; body: string; at: string }

export function Chat({ bubbles, locale, label }: { bubbles: Bubble[]; locale: Locale; label: string }) {
  return (
    <ol className="chat" aria-label={label}>
      {bubbles.map((bubble) => (
        <li key={bubble.id} className={bubble.mine ? "mine" : undefined}>
          <p dir="auto">{bubble.body}</p>
          <span><bdi>{bubble.who}</bdi>{locale === "ar" ? "، " : ", "}<time dateTime={bubble.at}>{formatDate(bubble.at, locale)}</time></span>
        </li>
      ))}
    </ol>
  );
}
