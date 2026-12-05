
#!/usr/bin/env python3
"""Stall: a simulated store where AI agents find tools, pay per call and use them.

Everything here is mocked: the catalog, prices, payments and results. A live
version would put real tool servers behind the same flow (an HTTP 402 quote,
a signed micropayment, then the response).

Usage:
    python stall.py                      # interactive mode
    python stall.py run "task" -b 0.05   # run an agent on one task
    python stall.py catalog [filter]     # list tools
    python stall.py --fast ...           # skip the simulated delays
"""
import argparse
import random
import re
import string
import sys
import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Callable, List, Optional

START_BALANCE = Decimal("5.000")
DEFAULT_CAP = Decimal("0.050")
STOPWORDS = {"and", "the", "for", "with", "this", "that", "from", "check", "there"}

@dataclass(frozen=True)
class Tool:
    id: str
    name: str
    by: str
    desc: str
    tags: str
    price: Decimal
    ms: int
    result: Callable[[str], str]


def _t(id, name, by, desc, tags, price, ms, result):
    return Tool(id, name, by, desc, tags, Decimal(price), ms, result)


TOOLS: List[Tool] = [
    _t("search", "Web Search", "Brightline", "Ranked web results with snippets and dates.",
       "search web news find lookup research cheap", "0.003", 380,
       lambda t: f"6 results. Top: \u201c{t[:40]}\u2026\u201d (3 sources agree)"),
    _t("reader", "Page Reader", "Parsley", "Fetch any URL and return clean markdown.",
       "read fetch url article page extract markdown", "0.002", 520,
       lambda t: "Extracted 1,840 words of markdown from the page."),
    _t("pdf", "PDF Extract", "Inkwell", "Text and tables from PDFs, scanned or not.",
       "pdf document table extract invoice contract", "0.006", 900,
       lambda t: "Parsed 12 pages, 3 tables, 0 OCR errors."),
    _t("flights", "Flight Prices", "Skyfare", "Live fares across airlines for a route and month.",
       "flight flights travel airfare fare trip lisbon airline cheap", "0.012", 760,
       lambda t: "Cheapest: $412 round trip, May 14 to May 22, one stop."),
    _t("weather", "Weather", "Nimbus", "Forecasts and history for any place.",
       "weather forecast rain temperature climate", "0.001", 210,
       lambda t: "Lisbon, mid-May: 21\u00b0C highs, 20% chance of rain."),
    _t("routes", "Geocoder and Routes", "Wayfinder", "Addresses to coordinates, plus travel times.",
       "map route distance address directions place drive geocode", "0.004", 300,
       lambda t: "Route found: 14.2 km, 26 min by car."),
    _t("fx", "Currency Rates", "Mintrate", "Mid-market FX rates updated every minute.",
       "currency exchange convert euros euro dollars money fx rate", "0.001", 150,
       lambda t: "1 USD = 0.92 EUR. $412 = \u20ac379.04."),
    _t("stt", "Transcribe", "Earwig", "Speech to text with speaker labels.",
       "audio transcribe speech podcast meeting recording voice", "0.015", 1400,
       lambda t: "Transcribed 18 min, 2 speakers, 94% confidence."),
    _t("vision", "Image Describe", "Squint", "Describe images and read text inside them.",
       "image photo vision describe ocr picture screenshot", "0.008", 640,
       lambda t: "Detected: receipt, 7 line items, total $23.40."),
    _t("stocks", "Stock and ETF Quotes", "Tickertape", "Prices, fees and holdings for listed funds.",
       "stock stocks market price ticker finance etf fund invest", "0.005", 240,
       lambda t: "VTI $281.10 (0.03% fee), SCHB $24.55 (0.03% fee)."),
    _t("sandbox", "Code Sandbox", "Boxfort", "Run Python in an isolated box and get stdout.",
       "code run python execute calculate compute script analyze", "0.010", 850,
       lambda t: "Exit 0. Printed 3 lines, 41 ms of CPU."),
    _t("email", "Email Verify", "Sendable", "Check that an address exists and can receive mail.",
       "email verify validate address lead outreach contact", "0.002", 330,
       lambda t: "Valid mailbox, not disposable, MX records found."),
]


def money(n: Decimal) -> str:
    return f"${n:.3f}"


def rid(n: int) -> str:
    return "".join(random.choices(string.ascii_lowercase.replace("l", "") + "23456789", k=n))


class Console:
    """Prints trace lines, with colour on a terminal and optional delays."""

    COLORS = {"d": "2", "pay": "33", "ok": "32", "bad": "31", "": "0"}

    def __init__(self, fast: bool = False):
        self.fast = fast
        self.tty = sys.stdout.isatty()

    def sleep(self, seconds: float) -> None:
        if not self.fast:
            time.sleep(seconds)

    def log(self, kind: str, text: str) -> None:
        if self.tty:
            print(f"\033[{self.COLORS[kind]}m{text}\033[0m")
        else:
            print(text)
        sys.stdout.flush()


class Wallet:
    """A session wallet created on arrival: no account, no API key."""

    def __init__(self, balance: Decimal = START_BALANCE):
        self.id = "w_" + rid(10)
        self.balance = balance
        self.receipts: List[tuple] = []  # (receipt id, tool name, amount)

    def pay(self, tool: Tool) -> str:
        self.balance -= tool.price
        rcpt = "#" + rid(5)
        self.receipts.append((rcpt, tool.name, tool.price))
        return rcpt

    def refill(self) -> None:
        self.balance = START_BALANCE

    def show(self) -> None:
        print(f"Wallet {self.id}: {money(self.balance)}")
        if not self.receipts:
            print("No receipts yet. Every paid call lands here.")
        for rcpt, name, amt in reversed(self.receipts):
            print(f"  {rcpt}  {name:<22} -{money(amt)}")


def call_tool(tool: Tool, task: str, wallet: Wallet, con: Console) -> Decimal:
    """The 402 flow: request, get a price quote, pay, get the result."""
    con.log("d", f"POST stall.example/tools/{tool.id}/call")
    con.sleep(0.35)
    if wallet.balance < tool.price:
        con.log("bad", f"402 Payment Required: quote {money(tool.price)}, wallet has "
                       f"{money(wallet.balance)}. Refill the wallet to continue.")
        return Decimal(0)
    con.log("pay", f"402 Payment Required: quote {money(tool.price)} for one call")
    con.sleep(0.45)
    wallet.pay(tool)
    con.log("d", f"Wallet signed and paid {money(tool.price)} to {tool.by}. No account or key used.")
    con.sleep(0.7 if tool.ms > 900 else tool.ms / 1600)
    con.log("ok", f"200 OK in {tool.ms} ms: {tool.result(task)}")
    return tool.price


def keywords(task: str) -> List[str]:
    words = dict.fromkeys(re.findall(r"[a-z]{3,}", task.lower()))
    return [w[:-1] if len(w) > 5 else w for w in words if w not in STOPWORDS]


def score(tool: Tool, words: List[str]) -> int:
    hay = f"{tool.tags} {tool.name}".lower()
    return sum(w in hay for w in words)


def run_agent(task: str, cap: Decimal, wallet: Wallet, con: Console) -> None:
    con.log("", f"$ agent: \u201c{task}\u201d")
    con.sleep(0.3)
    con.log("d", "search_catalog(task) ...")
    con.sleep(0.5)
    words = keywords(task)
    hits = sorted(((t, score(t, words)) for t in TOOLS), key=lambda x: (-x[1], x[0].price))
    hits = [(t, s) for t, s in hits if s > 0]
    if not hits:
        con.log("bad", "No tool in the catalog matches this task. Try naming what you need, "
                       "like flights, a PDF or a stock.")
        return
    plural = "es" if len(hits) > 1 else ""
    con.log("", f"Found {len(hits)} match{plural}: " + ", ".join(f"{t.name} {money(t.price)}" for t, _ in hits))
    picked: List[Tool] = []
    total = Decimal(0)
    for tool, _ in hits:
        if len(picked) >= 4:
            con.log("d", f"Skipped {tool.name}: the agent buys at most 4 tools per task.")
        elif total + tool.price > cap:
            con.log("d", f"Skipped {tool.name}: would pass the {money(cap)} cap.")
        else:
            picked.append(tool)
            total += tool.price
    for tool in picked:
        spent += call_tool(tool, task, wallet, con)
        con.sleep(0.25)
    s = "" if len(picked) == 1 else "s"
    con.log("ok", f"Done. {len(picked)} tool{s} used, {money(spent)} spent, "
                  f"{time.perf_counter() - start:.1f} s.")


def find_tool(key: str) -> Optional[Tool]:
    key = key.lower()
    return next((t for t in TOOLS if t.id == key or t.name.lower() == key), None)


def print_catalog(filter_text: str = "") -> None:
    q = filter_text.lower().strip()
    shown = [t for t in TOOLS if not q or q in f"{t.tags} {t.name} {t.desc} {t.by}".lower()]
    if not shown:
        print("No tools match that filter. Clear it to see the full catalog.")
    for t in shown:
        print(f"{t.id:<8} {t.name} by {t.by}  {money(t.price)} per call")
        print(f"         {t.desc}")


HELP = """Commands:
  run <task>         the agent picks tools and pays for them
  call <tool id>     call one tool directly (see catalog for ids)
  catalog [filter]   list tools
  wallet             balance and receipts
  budget <amount>    spending cap per task, for example 0.05
  refill             reset the wallet to $5
  quit"""


def interactive(wallet: Wallet, con: Console) -> None:
    cap = DEFAULT_CAP
    print("Stall: agents find tools, pay per call and use them. No account, no API key.")
    print("(Simulation: catalog, prices, payments and results are mocked.)")
    print(f"Session wallet {wallet.id} created with {money(wallet.balance)}. Type 'help'.\n")
    while True:
        try:
            line = input("stall> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        cmd, _, arg = line.partition(" ")
        arg = arg.strip()
        if cmd in ("quit", "exit", "q"):
            return
        elif cmd == "help":
            print(HELP)
        elif cmd == "run" and arg:
            run_agent(arg, cap, wallet, con)
        elif cmd == "call" and arg:
            tool = find_tool(arg)
            if tool:
                call_tool(tool, "", wallet, con)
            else:
                print("No tool with that id. Type 'catalog' to see the ids.")
        elif cmd == "catalog":
            print_catalog(arg)
        elif cmd == "wallet":
            wallet.show()
        elif cmd == "budget":
            try:
                cap = Decimal(arg)
                print(f"Spending cap is now {money(cap)} per task.")
            except Exception:
                print("Enter an amount, for example: budget 0.05")
        elif cmd == "refill":
            wallet.refill()
            print(f"Wallet refilled to {money(wallet.balance)}.")
        elif line:
            print("Unknown command. Type 'help' for the list.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fast", action="store_true", help="skip simulated delays")
    sub = ap.add_subparsers(dest="cmd")
    r = sub.add_parser("run", help="run an agent on a task")
    r.add_argument("task")
    r.add_argument("-b", "--budget", type=Decimal, default=DEFAULT_CAP, help="spending cap in dollars")
    c = sub.add_parser("catalog", help="list tools")
    c.add_argument("filter", nargs="?", default="")
    args = ap.parse_args()

    con, wallet = Console(args.fast), Wallet()
    if args.cmd == "run":
        run_agent(args.task, args.budget, wallet, con)
        print()
        wallet.show()
    elif args.cmd == "catalog":
        print_catalog(args.filter)
    else:
        interactive(wallet, con)


if __name__ == "__main__":
    main()
