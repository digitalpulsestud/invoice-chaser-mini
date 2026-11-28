#!/usr/bin/env python3
"""invoice-chaser-mini: pick the right reminder rung for an overdue invoice.

Free simplified engine of the 5-rung chase ladder. The paid kit (link in README)
adds a 6-rung calendar version, ageing chart, script picker and write-off score.
Stdlib only. Python 3.8+.
"""
import argparse, csv, sys
from datetime import date, timedelta

RUNGS = [
    (1,  "Warm nudge",        "Remove the accident excuse. One line, invoice attached."),
    (7,  "Date request",      "Convert silence into a date: 'Which day works?'"),
    (14, "Terms on record",   "Firm: due date, late-fee clause, payment link."),
    (21, "Consequence",       "Calm: new work paused until this is settled."),
    (30, "Decision",          "Offer a plan, write off, or file a claim. Choose one."),
]

TEMPLATES = {
1: ("Subject: Invoice {inv} - quick nudge\n\nHi {client},\n\nJust a short note that invoice {inv} for {amount} was due on {due}. It may have slipped through - the invoice is attached again.\n\nCould you confirm it is on track?\n\nThanks,\n{me}",),
7: ("Subject: Invoice {inv} - which day works?\n\nHi {client},\n\nInvoice {inv} for {amount} is now {overdue} days past the {due} due date.\n\nRather than guess, one question: which day this week can I expect payment?\n\nThanks,\n{me}",),
14: ("Subject: Invoice {inv} - payment status and terms\n\nHi {client},\n\nInvoice {inv} ({amount}) was due {due} and is {overdue} days outstanding. Per our agreement, a late fee of {fee_rule} applies from here.\n\nPlease settle by reply within 3 business days, or send me the date you need.\n\nRegards,\n{me}",),
21: ("Subject: Invoice {inv} - work paused pending payment\n\nHi {client},\n\nInvoice {inv} ({amount}) is {overdue} days overdue despite my notes on {d1}, {d2}, and {d3}.\n\nI have paused new work and upcoming drafts until payment lands. Nothing personal - this keeps things fair for everyone I work with.\n\nIf something about the invoice is wrong, reply and I will fix it today.\n\nRegards,\n{me}",),
30: ("Subject: Invoice {inv} - let's close this out\n\nHi {client},\n\nInvoice {inv} ({amount}) is {overdue} days overdue. Time to pick one of three paths, your choice:\n\n1) Pay in full by a date you set in your reply\n2) A written instalment plan (I'll draft it in one page)\n3) We part ways and I pursue it through {claim_route}\n\nReply with 1, 2, or 3. Either way this gets closed this week.\n\nRegards,\n{me}",),
}

def pick_rung(days_overdue: int):
    rung = None
    for threshold, name, goal in RUNGS:
        if days_overdue >= threshold:
            rung = (threshold, name, goal)
    if rung is None:
        return None
    idx = [t for t, _, _ in RUNGS].index(rung[0])
    nxt = RUNGS[idx + 1] if idx + 1 < len(RUNGS) else None
    return rung, nxt

def render(threshold, name, goal, ctx):
    body = TEMPLATES[threshold][0].format(**ctx)
    head = f"RUNG {threshold}d - {name.upper()}\nGoal: {goal}\n" + "-" * 46
    return head + "\n" + body

def main():
    p = argparse.ArgumentParser(description="Pick the chase rung and print a ready email.")
    p.add_argument("--issued", help="invoice issue date YYYY-MM-DD")
    p.add_argument("--terms", type=int, default=14, help="payment terms in days (default 14)")
    p.add_argument("--amount", help="outstanding amount, e.g. $1,200")
    p.add_argument("--client")
    p.add_argument("--inv", default="001", help="invoice number")
    p.add_argument("--me", default="[your name]")
    p.add_argument("--fee-rule", default="1.5% per month", help="late fee wording from your contract")
    p.add_argument("--claim-route", default="the small claims process")
    p.add_argument("--today", default=None, help="override today, YYYY-MM-DD (for testing)")
    p.add_argument("--csv", default=None, help="batch mode: CSV with invoice,client,amount,issued,terms")
    a = p.parse_args()

    if not a.csv and not (a.issued and a.amount and a.client):
        p.error("single mode needs --issued --amount --client (or use --csv)")
    today = date.fromisoformat(a.today) if a.today else date.today()

    if a.csv:
        with open(a.csv) as f:
            rows = list(csv.DictReader(f))
        print(f"CHASE QUEUE - as of {today.isoformat()}")
        for r in rows:
            due = date.fromisoformat(r["issued"]) + timedelta(days=int(r["terms"]))
            overdue = (today - due).days
            res = pick_rung(overdue)
            if res is None:
                print(f"  {r['invoice']:>6}  {r['client']:<24} {r['amount']:>10}  due {due}  -  not due yet, no action")
            else:
                (threshold, name, _), nxt = res
                nxt_s = f"next rung in {nxt[0]-overdue}d" if nxt else "final rung - decide"
                print(f"  {r['invoice']:>6}  {r['client']:<24} {r['amount']:>10}  {overdue:>3}d overdue  RUNG {threshold}d {name:<16} {nxt_s}")
        return

    due = date.fromisoformat(a.issued) + timedelta(days=a.terms)
    overdue = (today - due).days
    if overdue < 1:
        print(f"Invoice {a.inv} is due {due}. Not overdue yet ({-overdue} days to go). Set a reminder for {due + timedelta(days=1)}.")
        return
    res = pick_rung(overdue)
    (threshold, name, goal), nxt = res
    d = { "inv": a.inv, "client": a.client, "amount": a.amount, "due": due.isoformat(),
          "overdue": overdue, "me": a.me, "fee_rule": a.fee_rule, "claim_route": a.claim_route,
          "d1": (due + timedelta(days=1)).isoformat(), "d2": (due + timedelta(days=7)).isoformat(),
          "d3": (due + timedelta(days=14)).isoformat() }
    print(render(threshold, name, goal, d))
    if nxt:
        print("-" * 46)
        print(f"Next rung: {nxt[0]}d ({nxt[1]}) on {due + timedelta(days=nxt[0])}")
    else:
        print("-" * 46)
        print("You are on the final rung. Decide: plan, write-off, or claim.")

if __name__ == "__main__":
    main()
