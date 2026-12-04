# Apex Retail & Distribution LLC — Inventory & Sales Prototype

## Launch on Windows or Mac
Install Python 3.10+. Open a terminal in this folder and run:

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

On Windows, use `py` instead of `python` if needed. Open the local URL shown in the terminal (normally http://localhost:8501). Keep the terminal open during the presentation.

## Logins
Usernames: `manager`, `bookkeeper`, `sales`, `inventory`. Password for all: `Demo123!`.

## Demo
1. Log in as manager and view dashboard (Bounty stock 20, reorder 10).
2. Sell 12 Bounty units; verify stock is now 8.
3. View low-stock report; Bounty is flagged.
4. Try to sell 10 more; observe rejection and unchanged inventory.
5. Receive 15 Bounty units; verify stock becomes 23.
6. Show sales report, gross profit, and audit history.
7. Sign in as sales; show inventory and gross profit access denied.
8. Reset demo data in Demo Guide as manager before rehearsing again.

## Architecture
Streamlit presentation layer -> Python business logic -> SQLite relational database (`products`, `sales`, `lines`, `movements`). Sales and inventory updates are committed atomically using SQLite `BEGIN IMMEDIATE` and rollback on error.

## Security and scope
This is an **academic proof of concept with simulated data**, not production-ready software. Demonstration credentials are intentionally shared and UI role checks are not a production authorization boundary. Do not publish this app on the internet or use real customer data. Missing features include supplier purchasing, returns, production authentication, backups, and third-party integrations.

## Suggested test cases to run and record
- Correct and incorrect login
- Duplicate SKU rejection
- Stock receipt adds correct quantity
- Sale deducts correct quantity and creates report record
- Overselling rejected without modifying inventory
- Low-stock warning when quantity <= reorder threshold
- Sales role blocked from inventory updates and gross profit
- Manager can view gross profit and audit history

Record screenshots and actual pass/fail outcomes. Do not claim tests passed without running them.
