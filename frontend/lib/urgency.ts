import type { Ticket, Urgency } from "./types";

export const urgencies: Urgency[] = ["emergency", "high", "normal", "low"];

/** Most urgent first. Requests that aren't sorted yet come before everything else. */
export const rank = (ticket: Ticket) => (ticket.urgency ? urgencies.indexOf(ticket.urgency) : -1);

/** The colour of a home's window. */
export const windowColour = (ticket: Ticket) => (ticket.status === "approved" || ticket.status === "solved" ? "done" : (ticket.urgency ?? "none"));
