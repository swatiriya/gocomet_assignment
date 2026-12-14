# British Auction in RFQ System

# Overview

This project is a simplified RFQ (Request for Quotation) system where buyers can create auctions and suppliers can submit competitive quotations.

The idea is to allow suppliers to compete by offering better prices while maintaining a fair bidding process. If certain bidding activities occur near the closing time, the auction is automatically extended to give other suppliers a chance to respond. However, bidding cannot continue beyond the forced closing time.

# Objectives

- Make the bidding process fair and transparent.
- Prevent last-minute bidding manipulation.
- Allow buyers to configure auction timings and extension rules.
- Help buyers obtain better quotations through supplier competition.

# Planned Features

- RFQ creation and auction configuration
- Supplier quote submission
- Automatic auction time extension
- Supplier ranking based on quoted prices
- Forced auction closure
- Auction listing and details
- Bidding and time-extension activity logs

# Tech Stack

- Frontend: React.js, HTML, CSS, JavaScript
- Backend: Node.js, Express.js
- Database: MongoDB
- Version Control:Git and GitHub
- API Testing:Postman

# Project Structure

- `frontend/` — Client-side application
- `backend/` — Server-side application
- `README.md` — Project documentation
- `.gitignore` — Files excluded from version control
- `docs` - System design and database docs

# Project Status

Currently under development.
