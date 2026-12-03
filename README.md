# Reconcile

An academic prototype for matching purchase orders, supplier invoices and payment records. It provides a discrepancy review queue, supporting values, review decisions and CSV exports.

## Run locally

Use Python 3.12 and a Node.js version supported by the Vite package in `frontend/package.json`.

```sh
python -m venv .venv
# Activate the virtual environment for your shell.
python -m pip install -r requirements.txt
cd frontend
npm ci
npm run build
cd ..
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8765
```

Open http://127.0.0.1:8765, then use **Seed Demo Dataset** and **Run 3-Way Match**. Keep the service local and use demonstration records. The prototype has no authenticated roles, and PDF extraction and repeat reconciliation have known limitations.

Run the unit tests from the project root with `python -m unittest discover -s tests -v`.
