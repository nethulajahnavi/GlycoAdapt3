GLYCOADAPT - LOCAL SETUP

Requirements:
- Windows 10/11
- Python 3.12 recommended
- Node.js 20.19+ or 22.12+

Run:
1. Extract this ZIP.
2. Double-click is not required; open the folder in VS Code.
3. Open PowerShell terminal and run: .\run_backend.ps1
4. Open a second PowerShell terminal and run: .\run_frontend.ps1
5. Open http://localhost:5173
6. Create an account on the login screen.
7. Go to New prediction. Demo mode is selected by default; click Load demo readings. No Nightscout URL or token is needed. These readings are synthetic.
8. To connect a real account, select Connect Nightscout; only then will the URL and optional read-only token fields appear.
8. Generate a forecast to test the Transformer pipeline.

Database:
- SQLite database is created automatically at backend/data/glucorag_history.db.
- User accounts, sessions and prediction history are stored locally.
- Each account sees its own saved prediction history.
- Back up the database file if you want to preserve local records.

Nightscout:
- Real import requires the user's own Nightscout site URL and a read-only token when the site requires authentication.
- The token is used only for the fetch request and is not stored.
- Never enter Nightscout API_SECRET or an administrator password.
- Demo Mode uses synthetic values from the local backend endpoint and does not connect to Nightscout. The demo button does not require a URL or token.

Important:
This is a local academic research prototype, not a production medical application. Do not use predictions for diagnosis, insulin dosing, medication changes or emergency decisions. Before public deployment, use HTTPS, secure secret management, rate limiting, account recovery, database encryption/backups, and a formal privacy/security review. Do not expose the local development server directly to the internet.
