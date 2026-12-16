"""Run 10 inputs per task, record latency/cost per route, compare to 'always strong'."""
import csv
import statistics as st

import gateway_app as g

REVIEWS = [
    "This product totally changed my morning routine!",
    "Broke after two days. Total waste of money.",
    "It's okay, does what it says, nothing special.",
    "Customer support was rude and never solved my issue.",
    "Absolutely love it, I've already bought a second one.",
    "Arrived on time. Packaging was fine.",
    "The battery dies within an hour. Disappointing.",
    "Best purchase I made this year, highly recommend!",
    "Not sure how I feel about it, works sometimes.",
    "Terrible quality, the colors faded after one wash.",
]
BUGS = [
    "def avg(xs): return sum(xs) / len(xs)  # crashes on []",
    "def add(x, items=[]):\n    items.append(x)\n    return items",
    "for i in range(len(a)+1):\n    print(a[i])",
    "fns = [lambda: i for i in range(3)]\nprint([f() for f in fns])  # prints [2, 2, 2]",
    "def is_even(n): return n % 2 == 1",
    "x = '5' + 3",
    "d = {'a': 1}\nprint(d['b'])",
    "def fact(n): return n * fact(n - 1)",
    "s = 'hello'\ns[0] = 'H'",
    "if x = 5:\n    print('five')",
]

PROMPTS = {
    "easy": "Reply with one word (positive/negative/neutral): {x}",
    "hard": "Explain the bug in this code and suggest a fix:\n{x}",
}

rows = []


def run(label, task, inputs, model):
    for i, x in enumerate(inputs):
        r = g.call_with_stats(model, PROMPTS[task].format(x=x))
        rows.append({"run": label, "task": task, "i": i, "model_used": r["model_used"],
                     "fell_back": r["fell_back"], "latency_s": round(r["latency_s"], 3),
                     "cost_usd": r["cost_usd"], "text": r["text"].replace("\n", " ")[:300]})


# Routed policy: easy -> EASY_MODEL, hard -> HARD_MODEL
run("routed", "easy", REVIEWS, g.ROUTES["easy"])
run("routed", "hard", BUGS, g.ROUTES["hard"])
# Baseline "always strong": easy task on HARD_MODEL (hard task is identical to routed)
run("always_strong", "easy", REVIEWS, g.HARD_MODEL)

with open("results.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)


def summarize(label, task):
    sel = [r for r in rows if r["run"] == label and r["task"] == task]
    lat = sorted(r["latency_s"] for r in sel)
    p95 = lat[min(len(lat) - 1, int(0.95 * len(lat)))]
    cost = sum(r["cost_usd"] for r in sel)
    return (f"| {task} | {label} | {sel[0]['model_used']} | {st.median(lat):.2f}s | {p95:.2f}s | "
            f"${cost / len(sel):.6f} | ${cost:.6f} | {sum(r['fell_back'] for r in sel)} |")


print("| Task | Run | Model | p50 latency | p95 latency | Avg cost/req | Total cost | Fallbacks |")
print("|---|---|---|---|---|---|---|---|")
for label, task in [("routed", "easy"), ("routed", "hard"), ("always_strong", "easy")]:
    print(summarize(label, task))

routed = sum(r["cost_usd"] for r in rows if r["run"] == "routed")
strong = (sum(r["cost_usd"] for r in rows if r["run"] == "always_strong")
          + sum(r["cost_usd"] for r in rows if r["run"] == "routed" and r["task"] == "hard"))
print(f"\nRouted total: ${routed:.6f} | Always-strong total: ${strong:.6f}")
if strong:
    print(f"Savings: {(strong - routed) / strong * 100:.1f}%")
