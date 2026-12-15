from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import main
from fastapi import HTTPException


class AuctionTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        with main.database() as db:
            schema = [r[0] for r in db.execute("SELECT sql FROM sqlite_master WHERE type='table'")]
        path = patch.object(main, "DB", Path(folder.name) / "test.db")
        path.start()
        self.addCleanup(path.stop)
        with main.database() as db:
            for statement in schema:
                db.execute(statement)
        clock = patch.object(main, "time", return_value=1000)
        self.now = clock.start()
        self.addCleanup(clock.stop)

    def create(self, rule="Any bid", deadline=1200):
        a = main.Auction(name="Delhi", pickup="2030-01-01", start=900,
                         closing=1060, deadline=deadline, window=1, extra=5, rule=rule)
        main.create(a)

    def bid(self, name, amount):
        main.submit(1, main.Quote(carrier=name, freight=amount, origin=0,
                    destination=0, transit=2, validity="2030-01-01"))

    def test_cap(self):
        self.create()
        self.bid("A", 100)
        self.assertEqual(main.detail(1)["closing"], 1200)
        self.now.return_value = 1200
        self.assertEqual(main.listing()[0]["status"], "Force Closed")
        with self.assertRaises(HTTPException):
            self.bid("B", 90)

    def test_rank(self):
        self.create("Rank change")
        self.bid("A", 10)
        self.bid("B", 30)
        self.assertEqual(main.detail(1)["closing"], 1060)
        self.bid("C", 20)
        self.assertEqual(main.detail(1)["closing"], 1200)

    def test_leader(self):
        self.create("New leader")
        self.bid("A", 10)
        self.bid("B", 10)
        self.assertEqual(main.detail(1)["closing"], 1060)
        self.bid("b", 9)
        self.assertEqual(main.detail(1)["closing"], 1200)
        with self.assertRaises(HTTPException):
            self.bid("B", 11)
        self.assertEqual(len(main.detail(1)["leaders"]), 2)
        self.assertEqual(len(main.detail(1)["bids"]), 3)

    def test_outside_window(self):
        self.create()
        self.now.return_value = 999
        self.bid("A", 15)
        self.now.return_value = 1060
        self.assertEqual(main.detail(1)["status"], "Closed")

    def test_invalid_deadline(self):
        with self.assertRaises(HTTPException):
            self.create(deadline=1060)
