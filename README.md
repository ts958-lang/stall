# Stall

A simulated store where AI agents find tools, get a price quote, pay per call and use the tool in one request, with no account, API key or setup.

**This is a working simulation.** The catalog, prices, payments and results are mocked. A live version would put real tool servers behind the same flow: an HTTP 402 price quote, a signed micropayment (see [x402](https://docs.opensea.io/docs/x402)), then the response, with the catalog published over MCP.

## Run it

Needs Python 3.8 or newer. No packages to install.

```bash
python stall.py                      # interactive mode
python stall.py run "Find cheap flights to Lisbon and check the weather" -b 0.05
python stall.py catalog stock        # list tools, optionally filtered
python stall.py --fast run "..."     # skip the simulated delays
```

In interactive mode, type `help` to see the commands (`run`, `call`, `catalog`, `wallet`, `budget`, `refill`).

## What it does

- Agent run: give it a task and a spending cap. It searches the catalog, picks tools within the cap, pays each quote from its wallet and prints the result.
- Session wallet: created on arrival with $5, with a receipt for every paid call.
- Catalog: 12 mock tools priced per call.

`index.html` is the same app as a browser page. Open it directly in a browser.

## Ideas to build next

- Discovery and ranking that picks the best tool for a task
- Per-agent spending policies and approvals
- Card-funded wallets
- Quality and reliability scoring for tools
- A way for providers to list their own tools
