# How a quote reaches the auction

```mermaid
flowchart TD
  A[React auction list] -->|GET /api/rfqs| B[FastAPI]
  C[New RFQ form] -->|POST /api/rfqs| B
  D[Quote form] -->|POST /api/rfqs/id/bids| B
  E[Auction details] -->|GET /api/rfqs/id| B
  B --> F{Bid accepted?}
  F -->|Yes| G[Save bid and any extension together]
  F -->|No| H[Return validation error]
  G --> I[(SQLite)]
  B -->|Read auctions and quotes| I
```

The Vite dev server forwards /api to port 8000. The list refreshes every five
seconds and details every second. The browser displays local times. The API
uses its own clock, so leaving the tab open cannot keep bidding open.

## One bid

1. Take a SQLite write lock before reading the current close. A second writer
   waits and then sees any change made by the first.
2. Accept bids from start inclusive to current close exclusive. A repeat
   carrier must reduce its own total. Equal prices across carriers go to the
   earlier submission.
3. Save the quote. Within the last X minutes, including the boundary, compare
   the ordered carriers before and after the bid.
4. Any bid always qualifies. Rank change needs an existing carrier to move.
   New leader needs a different carrier to replace an existing L1. A first
   bid only triggers the Any bid rule.
5. Add Y minutes to the current close, capped at forced close. Record the
   reason only if time actually changed. Commit both writes together.

A scheduled RFQ becomes active at start. An auction that expires at its forced
limit shows Force Closed. An earlier expiry stays Closed. No background job is needed.

## Scope

All RFQs here are British auctions. This local demo uses carrier names as
identities and has no authentication. Anyone with access can bid under any name.
For larger auctions, fetching the full bid history every second would be costly.
