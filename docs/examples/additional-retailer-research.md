# Additional retailer research (2026-12-09)

Status: proposal only; no provider credentials, live API calls, dataset copies or runtime changes.

## Goal

Add useful price and offer coverage for Netto, Lidl and Min Købmand without
changing the existing delivery/cart semantics. The upstream roadmap emphasizes
stores with home delivery; discuss an optional price-only integration with the
maintainer before adding it to the default store registry.

## Candidate sources

- Prej: https://prej.dk/api/dokumentation and https://prej.dk/api/daekning.
  Documented REST and Streamable HTTP MCP APIs, chain-level prices and offers
  with uneven coverage. All three target chains are listed. Netto's catalog is
  not a structured flyer; Lidl has limited barcode matching. Local stock,
  checkout and delivery are not established by this data.
- Salling Group: https://prod-oas-website.azurewebsites.net/. Official store
  and food-waste APIs are a possible separate Netto feature, not evidence of
  a complete normal-price assortment. Developer registration is required.
- Tjek: https://tjek.com/apis-and-sdks. Commercial catalog API; access and
  reuse rights would need confirmation.

## Recommended experiment

First evaluate Prej as an independent optional source, using a personal API
key only in a local process. Its published free plan allows noncommercial
open source and personal evaluation, 25 calls/day, with paid plans for
commercial use. The key must not be shared. Prices update nightly; do not
describe these as real-time stock. Public outputs require attribution and
the provider prohibits dataset redistribution. Read the current terms:
https://prej.dk/vilkaar-api and https://prej.dk/api before using it.
Do not commit captured data without permission; use synthetic contract
fixtures, clearly labeled as such, until authorized real fixtures are available.

Prej already offers a remote MCP endpoint at https://api.prej.app/mcp
with OAuth, see https://prej.dk/ai. Test it independently before duplicating
functionality. ChatGPT custom connector eligibility must be verified for the
actual account. No purchase or sign-up is part of this proposal.

## Acceptance criteria for a future adapter

- Explicit opt-in; missing credentials never disrupt existing stores.
- Document chain and source, price observation date, product identifiers,
  pack sizes, offer validity, loyalty and multi-buy conditions if known.
- Convert minor currency units only as specified by the provider contract.
- Never infer local availability or a complete assortment from a listing.
- Never rank an incomplete basket as the cheapest; separate store visits
  from home-delivery comparisons and mark unknown fees and minimums.
- Respect provider quotas, including per-item basket fanout; fail clearly on
  401/403/429 and avoid bulk extraction.
- No account, order or cart writes. No shared API key or live network in CI.
- Review schema and source attribution implications with upstream before
  integrating into its public tool contract.
- Test missing/stale/partial prices, unmatchable EANs, offer restrictions,
  malformed responses, timeouts and quota errors.

## Next step

Verify the documented API contract and obtain authorized evaluation access
before writing a live adapter. Keep this research separate from the
read-only MCP pull request and existing meal-planning skill.
