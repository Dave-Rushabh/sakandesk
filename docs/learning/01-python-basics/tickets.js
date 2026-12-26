// Run: node tickets.js        Compare line by line with tickets.py

const tickets = [
  { unit: "504", text: "AC stopped", urgency: "high", cost: 350 },
  { unit: "102", text: "Sink drips", urgency: "normal", cost: 120 },
  { unit: "702", text: "Ants on balcony", urgency: "low", cost: null },
];

// 1. A function with a default value, and a template literal
function describe(ticket, currency = "AED") {
  if (ticket.cost === null) {
    return `Unit ${ticket.unit}: ${ticket.text} (no price yet)`;
  }
  return `Unit ${ticket.unit}: ${ticket.text} (${ticket.cost} ${currency})`;
}

// 2. Loop
for (const ticket of tickets) {
  console.log(describe(ticket));
}

// 3. filter + map
const urgentUnits = tickets.filter((t) => t.urgency === "high").map((t) => t.unit);
console.log("Urgent:", urgentUnits);

// 4. Sum, treating null as 0
const total = tickets.reduce((sum, t) => sum + (t.cost ?? 0), 0);
console.log("Total:", total);

// 5. Errors
function findTicket(unit) {
  const ticket = tickets.find((t) => t.unit === unit);
  if (!ticket) throw new Error(`No ticket for unit ${unit}`);
  return ticket;
}
try {
  findTicket("999");
} catch (error) {
  console.log("Problem:", error.message);
}

// 6. Class
class Technician {
  constructor(name) {
    this.name = name;
    this.jobs = [];
  }
  assign(ticket) {
    this.jobs.push(ticket.unit);
    return this.jobs.length;
  }
}
const imran = new Technician("Imran");
imran.assign(tickets[0]);
console.log(imran.name, imran.jobs);

// 7. Watch out: an empty array is truthy in JavaScript
console.log("Empty list counts as:", [] ? "true" : "false");
