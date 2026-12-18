# Frontend AI Context Extension

## Goal

Update the existing frontend so the AI chat automatically receives the currently selected customer and payment context.

The user should no longer need to repeatedly type an email address or payment ID when those records are already selected in the UI.

This is a small extension of the existing frontend. Do not redesign the application.

---

# 1. Backend contract

The backend `POST /ai/answer` request now supports:

```json
{
  "question": "string",
  "customer_email": "string | null",
  "payment_id": "number | null"
}
```

Existing response behavior remains unchanged.

Use the actual existing frontend API layer and types.

Do not create a new AI endpoint.

---

# 2. Update the AI request type

Find the existing AI request TypeScript type/interface.

It should support:

```ts
export interface AIRequest {
  question: string;
  customer_email?: string | null;
  payment_id?: number | null;
}
```

Preserve any existing fields if the frontend already has additional required fields.

---

# 3. Use current frontend selection

The existing UI already has selected customer/payment state.

When sending a chat message, include:

```text
customer_email = selected customer's email
payment_id = selected payment's ID
```

Example request:

```json
{
  "question": "какие у меня платежи?",
  "customer_email": "borov1@example.com",
  "payment_id": null
}
```

If a payment is selected:

```json
{
  "question": "расскажи про этот платеж",
  "customer_email": "borov1@example.com",
  "payment_id": 17
}
```

If nothing is selected:

```json
{
  "question": "какие у меня платежи?",
  "customer_email": null,
  "payment_id": null
}
```

Do not invent or guess identifiers in the frontend.

---

# 4. Chat API call

Update the existing `askAI` / AI API helper so it sends the optional fields.

Conceptually:

```ts
await askAI({
  question,
  customer_email: selectedCustomer?.email ?? null,
  payment_id: selectedPayment?.id ?? null,
});
```

Use the real variable/state names already present in the frontend.

Do not duplicate the AI API helper if one already exists.

---

# 5. Selection behavior

The AI context must reflect the current visible selection.

Rules:

```text
Customer selected, no payment selected
→ send customer_email
→ payment_id = null

Customer + payment selected
→ send both

Nothing selected
→ send both as null
```

If the user switches to another customer:

```text
clear selected payment
```

unless the existing frontend already guarantees that the selected payment belongs to the new customer.

A payment from Customer A must never remain selected when Customer B becomes active.

---

# 6. UI indicator

Add a small, non-intrusive context indicator near the AI chat.

Example:

```text
AI context:
Alice Brown
alice@example.com
Payment #17
```

If only customer is selected:

```text
AI context:
Alice Brown
alice@example.com
```

If nothing is selected:

```text
AI context:
No customer selected
```

Keep it compact.

This is useful so the operator understands what context the AI is currently receiving.

---

# 7. Do not modify the user's message

Do not silently rewrite the chat input to include the email/payment ID.

For example, if the user writes:

```text
верни деньги за этот платеж
```

the visible message should remain exactly that.

The customer/payment identifiers are sent separately in the API payload.

Do not display an artificial message such as:

```text
верни деньги за этот платеж, customer_email=..., payment_id=...
```

---

# 8. Existing quick actions

If there are buttons such as:

```text
Use in chat
Refund selected payment
Show payments
```

they may continue prefilling natural-language text.

However, they should rely on the selected context as well.

Do not require the generated prompt to repeat the customer email/payment ID merely because the backend now receives them separately.

A concise prompt is preferred:

```text
Refund this payment according to company policy.
```

instead of:

```text
Alice at alice@example.com wants a refund for payment #17...
```

when the selection already provides that information.

---

# 9. Important safety behavior

Frontend selection is only context.

Do not implement any business decisions in the frontend.

Do not add logic such as:

```ts
if (payment.amount <= 100) {
  autoRefund();
}
```

The backend/AI still verifies:

- customer data;
- payment data;
- subscription;
- policy;
- refund eligibility;
- approval requirements.

Frontend only sends identifiers.

---

# 10. Error handling

If the selected payment no longer exists or backend rejects it:

- show the existing AI/backend error normally;
- do not retry using guessed IDs;
- do not automatically select another payment.

---

# 11. No new dependencies

Do not add:

- Redux;
- Zustand;
- React Query;
- new routing libraries;
- new UI frameworks

just for this change.

Reuse the existing application state and API client.

---

# 12. Files likely to change

Inspect the existing frontend first.

Likely files:

```text
src/types/ai.ts
src/api/ai.ts
src/components/...AIChat...
src/App.tsx or workspace state owner
```

Only modify what is actually necessary.

Do not reorganize the frontend architecture.

---

# 13. Manual validation

After implementation, verify these exact scenarios.

## Test 1 — selected customer

Select:

```text
borov1@example.com
```

Do not select a payment.

Ask:

```text
какие у меня платежи?
```

Expected:

- frontend sends `customer_email`;
- frontend sends `payment_id = null`;
- AI should not need the user to repeat the email.

---

## Test 2 — selected payment

Select a customer and one of their payments.

Ask:

```text
расскажи про этот платеж
```

Expected:

- frontend sends customer email;
- frontend sends selected payment ID;
- AI should understand which payment is referenced.

---

## Test 3 — no selection

Clear customer/payment selection.

Ask:

```text
какие у меня платежи?
```

Expected:

- frontend sends no customer/payment context;
- AI may ask for identifying information;
- frontend does not guess.

---

# 14. Technical validation

Run:

```bash
npm run build
```

Fix all TypeScript/build errors.

Do not run expensive AI evaluation suites as part of this frontend-only change.

Only the three manual AI checks above are needed.

---

# 15. Final response expected from Codex

After implementation, report briefly:

1. files changed;
2. where selected customer/payment state is read from;
3. the exact `/ai/answer` payload now sent;
4. whether customer switching clears stale payment selection;
5. whether `npm run build` passes.

Do not provide a long tutorial.

Implement the change directly in the existing frontend.
