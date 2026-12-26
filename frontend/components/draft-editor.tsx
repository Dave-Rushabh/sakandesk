"use client";
import { useActionState } from "react";
import { reviewDraft } from "@/lib/actions";
import { dictionaries, type Locale } from "@/lib/i18n";
import type { Draft, Language } from "@/lib/types";

/** The suggested reply. Every button uses the text in the box, saved or not. */
export function DraftEditor({ draft, language, locale, mayReview }: { draft: Draft; language: Language; locale: Locale; mayReview: boolean }) {
  const { ticket: t, errors } = dictionaries[locale];
  const [state, action, pending] = useActionState(reviewDraft, {});
  const other = language === "ar" ? "en" : "ar";
  const texts = { en: draft.body_en, ar: draft.body_ar };
  return (
    <form action={action} onReset={(event) => event.preventDefault()}>
      <input type="hidden" name="id" value={draft.id} />
      <input type="hidden" name="original" value={texts[language]} />
      <p className="quiet" id="draft-help">{t.suggestedHelp[language]}</p>
      <textarea name="body" defaultValue={texts[language]} lang={language} dir={language === "ar" ? "rtl" : "ltr"}
        rows={6} maxLength={2000} required aria-labelledby="draft-title" aria-describedby="draft-help" />
      <details>
        <summary>{t.inOther[other]}</summary>
        {draft.edited && <p className="quiet">{t.edited}</p>}
        <p className="letter" lang={other} dir={other === "ar" ? "rtl" : "ltr"}>{texts[other]}</p>
      </details>
      <div className="actions">
        {mayReview && (
          <div className="approve">
            <button className="button primary" name="intent" value="approve" disabled={pending}>
              {pending ? t.approving : draft.proposed_slot ? t.approveVisit : t.approve}
            </button>
          </div>
        )}
        <button className="button" name="intent" value="save" disabled={pending}>{t.save}</button>
        {mayReview && <button className="button" name="intent" value="reject" formNoValidate disabled={pending}>{t.reject}</button>}
      </div>
      {state.error && <p className="error" role="alert">{errors[state.error]}</p>}
      {state.done && <p className="success" role="status">{t.saved}</p>}
    </form>
  );
}
