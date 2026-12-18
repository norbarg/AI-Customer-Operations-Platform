# AI Customer Operations

The React workspace reads customer and case data from FastAPI. Configure the backend in the repository root first. With the Python environment, migrations and local demo data in place, run these commands from the root in PowerShell.

```powershell
docker compose up -d
$env:DEBUG = 'true'
uv run uvicorn app.main:app --reload
```

In a second terminal, run the following commands.

```powershell
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. Development CORS allows this exact origin when backend debug mode is enabled. The optional frontend/.env setting `VITE_API_URL=http://localhost:8000` defaults to the local API. Keep all credentials on the backend.

## Workspace

- Select a customer and inspect their subscription and records. Click a row to focus the case. Expand the case items for details.
- Quick actions only fill the composer. Send submits the original question with separate `customer_email` and `payment_id` fields. Each defaults to `null`. Select a payment row to include it. Use the × buttons in **AI context** to clear the payment or both selections. Chat history stays in session storage per customer.
- Choose a reviewer for pending approvals. A single active reviewer is preselected. Approve and Reject submit real decisions. The workspace fetches fresh records after each decision and AI request.
- Approvals identify payments through their payload. Requests without an approval have no structured payment ID. In this case the selected payment is labelled separately.

## Test billing data

Select a customer and check their name, email and ID. If they have no subscription, use **Create subscription** to choose a plan and seat count. An optional end date uses local time. Each customer can have one subscription.

Use **Billing · Create payment** to inspect the subscription and add a payment record. Leave the external ID blank or enter a unique value. **Mark as failed after creation** makes a separate PATCH request after the server creates the record. If that update fails, check the saved payment before retrying.

**Use in chat** prepares a refund request for the selected payment. Review the draft before sending it. Billing actions write demo records to FastAPI and do not charge a card.

Run `npm run lint` and `npm run build` in frontend to verify changes.
