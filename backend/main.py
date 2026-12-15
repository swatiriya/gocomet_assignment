import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from time import time
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="Freight desk")
DB = Path(__file__).with_name("freight.db")


@contextmanager
def database():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    try:
        with db:
            db.execute("PRAGMA foreign_keys=ON")
            yield db
    finally:
        db.close()


with database() as db:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS auctions (
            id INTEGER PRIMARY KEY, name TEXT, pickup TEXT,
            start INTEGER, initial_close INTEGER, closing INTEGER, deadline INTEGER,
            window INTEGER, extra INTEGER, rule TEXT
        );
        CREATE TABLE IF NOT EXISTS bids (
            id INTEGER PRIMARY KEY, auction INTEGER REFERENCES auctions(id),
            carrier TEXT, freight INTEGER, origin INTEGER, destination INTEGER,
            transit INTEGER, validity TEXT, submitted INTEGER,
            total INTEGER GENERATED ALWAYS AS (freight + origin + destination) STORED
        );
        CREATE TABLE IF NOT EXISTS extensions (
            bid INTEGER PRIMARY KEY REFERENCES bids(id), reason TEXT,
            old_close INTEGER, new_close INTEGER
        );
        CREATE INDEX IF NOT EXISTS by_auction ON bids(auction, total, id);
    """)


class Auction(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)
    pickup: date
    start: int = Field(ge=0, lt=253402300800)
    closing: int = Field(ge=0, lt=253402300800)
    deadline: int = Field(ge=0, lt=253402300800)
    window: int = Field(gt=0, le=525600)
    extra: int = Field(gt=0, le=525600)
    rule: Literal["Any bid", "Rank change", "New leader"]


class Quote(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    carrier: str = Field(min_length=1, max_length=80)
    freight: int = Field(gt=0, le=10**12)
    origin: int = Field(ge=0, le=10**12)
    destination: int = Field(ge=0, le=10**12)
    transit: int = Field(gt=0, le=3650)
    validity: date


def status(a, now):
    if now < a["start"]:
        return "Scheduled"
    if now < a["closing"]:
        return "Active"
    return "Force Closed" if a["closing"] == a["deadline"] else "Closed"


def get_auction(db, number):
    a = db.execute("SELECT * FROM auctions WHERE id=?", (number,)).fetchone()
    if not a:
        raise HTTPException(404, "RFQ not found")
    return dict(a)


def quotes(db, number):
    return [dict(row) for row in db.execute("""
        SELECT b.*, e.reason, e.old_close, e.new_close
        FROM bids b LEFT JOIN extensions e ON e.bid=b.id
        WHERE b.auction=? ORDER BY total, b.id
    """, (number,))]


def ranking(bids):
    # The first row per carrier is its cheapest quote.
    best = {}
    for bid in bids:
        best.setdefault(bid["carrier"].casefold(), bid)
    return best


@app.post("/api/rfqs", status_code=201)
def create(a: Auction):
    if not a.start < a.closing < a.deadline or a.closing <= time():
        raise HTTPException(422, "Close after both start and now. Set forced close later.")
    with database() as db:
        result = db.execute("""
            INSERT INTO auctions(name,pickup,start,initial_close,closing,deadline,window,extra,rule)
            VALUES(:name,:pickup,:start,:closing,:closing,:deadline,:window,:extra,:rule)
        """, a.model_dump(mode="json"))
        return {"id": result.lastrowid}


@app.get("/api/rfqs")
def listing():
    with database() as db:
        rows = db.execute("""
            SELECT a.*, MIN(b.total) AS lowest FROM auctions a
            LEFT JOIN bids b ON a.id=b.auction GROUP BY a.id ORDER BY a.id DESC
        """)
        now = int(time())
        return [dict(row, status=status(row, now)) for row in rows]


@app.get("/api/rfqs/{number}")
def detail(number: int):
    with database() as db:
        db.execute("BEGIN")
        a = get_auction(db, number)
        bids = quotes(db, number)
        now = int(time())
        return dict(a, status=status(a, now), bids=bids, now=now,
                    leaders=list(ranking(bids).values()))


def should_extend(rule, before, after):
    if rule == "Any bid":
        return True
    if rule == "New leader":
        return bool(before) and before[0] != after[0]
    return any(old != new for old, new in zip(before, after))


@app.post("/api/rfqs/{number}/bids", status_code=201)
def submit(number: int, q: Quote):
    with database() as db:
        # Wait for other writers before checking the clock or comparing prices.
        db.execute("BEGIN IMMEDIATE")
        a = get_auction(db, number)
        now = int(time())
        if status(a, now) != "Active":
            raise HTTPException(409, "Bidding is not open.")
        before = ranking(quotes(db, number))
        previous = before.get(q.carrier.casefold())
        if previous and q.freight + q.origin + q.destination >= previous["total"]:
            raise HTTPException(409, "Lower your previous total to bid again.")
        bid = db.execute("""
            INSERT INTO bids(auction,carrier,freight,origin,destination,transit,validity,submitted)
            VALUES(:auction,:carrier,:freight,:origin,:destination,:transit,:validity,:now)
        """, dict(q.model_dump(mode="json"), auction=number, now=now))
        close = a["closing"]
        if close - now <= a["window"] * 60 and close < a["deadline"]:
            after = ranking(quotes(db, number))
            if should_extend(a["rule"], list(before), list(after)):
                end = min(close + a["extra"] * 60, a["deadline"])
                db.execute("UPDATE auctions SET closing=? WHERE id=?", (end, number))
                db.execute("INSERT INTO extensions VALUES(?,?,?,?)",
                           (bid.lastrowid, a["rule"], close, end))
        return {"id": bid.lastrowid}
@app.get("/")
def home():
    return {"message": "RFQ backend is running successfully"}