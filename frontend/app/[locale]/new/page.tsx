import { notFound } from "next/navigation";
import { DemoNote } from "@/components/demo-note";
import { TicketForm } from "@/components/ticket-form";
import { api } from "@/lib/api";
import { dictionaries, isLocale } from "@/lib/i18n";

export default async function NewTicket({ params }: PageProps<"/[locale]/new">) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  return <TicketForm units={await api.units()} locale={locale} note={<DemoNote t={dictionaries[locale]} />} />;
}
