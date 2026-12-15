# SQLite schema

Each auction has many bids. A bid has zero or one extension.
The CREATE TABLE statements live in backend/main.py.

| Table | Key | Other columns |
| --- | --- | --- |
| auctions | id (integer PK) | name and pickup (text), start, initial_close, closing, deadline, window and extra (integers), rule (text) |
| bids | id (integer PK) | auction (FK to auctions.id), carrier (text), freight, origin, destination, total and transit (integers), validity (text), submitted (integer) |
| extensions | bid (PK and FK to bids.id) | reason (text), old_close and new_close (integers) |

Times use Unix seconds. Pickup and quote validity are YYYY-MM-DD dates.
Window and extra use minutes. Transit uses days. Charges use whole rupees.
SQLite computes total as freight + origin + destination.

The index on (auction, total, id) supports reading bids in price order.
The first row per trimmed, case-insensitive carrier name determines its rank.
Older quotes remain visible. The activity feed joins extensions to bids by bid ID,
so each change can be traced to the quote that caused it.
