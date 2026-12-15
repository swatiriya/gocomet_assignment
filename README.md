# British Auction in RFQ System

# Overview

This project is a simplified RFQ (Request for Quotation) system where buyers can create auctions and suppliers can submit competitive quotations.

The idea is to allow suppliers to compete by offering better prices while maintaining a fair bidding process. If certain bidding activities occur near the closing time, the auction is automatically extended to give other suppliers a chance to respond. However, bidding cannot continue beyond the forced closing time.

# Objectives

- Make the bidding process fair and transparent.
- Prevent last-minute bidding manipulation.
- Allow buyers to configure auction timings and extension rules.
- Help buyers obtain better quotations through supplier competition.

# Features

- RFQ creation and auction configuration
- Supplier quote submission
- Automatic auction time extension
- Supplier ranking based on quoted prices
- Forced auction closure
- Auction listing and details
- Bidding and time-extension activity logs

# Tech Stack

- Frontend: React.js, HTML, CSS, JavaScript
- Backend: Python, FastAPI
- Database: SQLite
- Version Control: Git and GitHub
- API Testing: FastAPI docs

# Project Structure

- `frontend/` — Client-side application
- `backend/` — Server-side application
- `README.md` — Project documentation
- `.gitignore` — Files excluded from version control
- `docs` - System design and database docs

## Run locally

Currently under development.
Use Python 3.11 or 3.12 and Node 22.12+ (22.x). From the project root in terminal one:

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

In a second terminal at the project root:

```sh
cd frontend
npm ci
npm run dev
```

Open the local address printed by Vite. FastAPI serves the [API docs](http://127.0.0.1:8000/docs).
SQLite creates backend/freight.db on startup. No account or database server is needed.
Run `python -m unittest` in backend with the virtual environment active.

## Try one auction

Create Delhi to Pune. Leave start at the current minute. Set close two minutes ahead
and forced close four minutes ahead. Choose New leader, X = 5 and Y = 3.
Submit ₹900 for Atlas and ₹850 for River with zero extra charges.
River takes L1. The activity log should show that the close moved by only two
minutes because the forced close limits it. Try ₹880 for River to see a rejection.

See [architecture](docs/HLD.md) and [schema](docs/database-schema.md).
