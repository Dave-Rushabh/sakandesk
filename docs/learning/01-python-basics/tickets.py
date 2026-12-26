# Run: python tickets.py       Compare line by line with tickets.js

tickets = [  # No const or let. Names use snake_case, not camelCase.
    {"unit": "504", "text": "AC stopped", "urgency": "high", "cost": 350},
    {"unit": "102", "text": "Sink drips", "urgency": "normal", "cost": 120},
    {"unit": "702", "text": "Ants on balcony", "urgency": "low", "cost": None},
]


# 1. A function with a default value, and an f-string.
#    A colon and indentation replace { }. Dictionary keys need ["..."], not a dot.
def describe(ticket, currency="AED"):
    if ticket["cost"] is None:
        return f"Unit {ticket['unit']}: {ticket['text']} (no price yet)"
    return f"Unit {ticket['unit']}: {ticket['text']} ({ticket['cost']} {currency})"


# 2. Loop
for ticket in tickets:
    print(describe(ticket))

# 3. A list comprehension does filter + map in one line:  [result  for item in list  if test]
urgent_units = [t["unit"] for t in tickets if t["urgency"] == "high"]
print("Urgent:", urgent_units)

# 4. Sum, treating None as 0
total = sum(t["cost"] or 0 for t in tickets)
print("Total:", total)


# 5. Errors: raise = throw, except = catch
def find_ticket(unit):
    for ticket in tickets:
        if ticket["unit"] == unit:
            return ticket
    raise ValueError(f"No ticket for unit {unit}")


try:
    find_ticket("999")
except ValueError as error:
    print("Problem:", error)


# 6. Class: __init__ is the constructor, and self (this) is written as the first argument
class Technician:
    def __init__(self, name):
        self.name = name
        self.jobs = []

    def assign(self, ticket):
        self.jobs.append(ticket["unit"])
        return len(self.jobs)


imran = Technician("Imran")  # no `new`
imran.assign(tickets[0])
print(imran.name, imran.jobs)

# 7. Watch out: an empty list is falsy in Python
print("Empty list counts as:", "true" if [] else "false")
