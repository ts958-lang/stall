# Stall

A simulated store where AI agents find tools, get a price quote, pay per call and use the tool in one request, with no account, API key or setup.

**This is a working simulation.** The catalog, prices, payments and results are mocked in the browser. A live version would put real tool servers behind the same flow: an HTTP 402 price quote, a signed micropayment (see [x402](https://docs.opensea.io/docs/x402)), then the response, with the catalog published over MCP.

## Run it

It's one static file. Open `index.html` in a browser, or serve the folder:

```bash
python3 -m http.server 8000
```

## What it does

- Agent run: type a task and set a spending cap. The agent searches the catalog, picks tools within the cap, pays each quote from its wallet and gets a result.
- Session wallet: created on arrival with $5, with a receipt tape for every paid call.
- Catalog: 12 mock tools priced per call, each with a "Call once" button.

## Ideas to build next

- Discovery and ranking that picks the best tool for a task
- Per-agent spending policies and approvals
- Card-funded wallets
- Quality and reliability scoring for tools
- A form for providers to list their own tools

## License

MIT
