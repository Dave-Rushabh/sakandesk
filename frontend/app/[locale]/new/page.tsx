import { notFound } from "next/navigation";
import { TicketForm } from "@/components/ticket-form";
import { api } from "@/lib/api";
import { dictionaries, isLocale } from "@/lib/i18n";

export default async function NewTicket({ params }: PageProps<"/[locale]/new">) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  const units = (await api.units()).filter((unit) => unit.tenant_name);
  return (
    <div className="narrow">
      <h1>{dictionaries[locale].form.title}</h1>
      <TicketForm units={units} locale={locale} />
    </div>
  );
}
