# AI Customer Operations Platform — Billing & Test Data Frontend Extension

## Goal

Extend the existing frontend with a simple **Billing / Test Data** workflow so a user can manually create and inspect subscriptions and payments for different customers without using Swagger.

This feature is primarily for local development and demonstration of the AI Customer Operations Platform.

The frontend must use the **existing FastAPI backend endpoints** and existing Pydantic schemas.

Do not duplicate billing logic in the frontend.

---

# 1. First inspect the backend

Before implementing anything:

1. Inspect the existing FastAPI routers for:
   - customers;
   - subscriptions;
   - payments.
2. Inspect the related Pydantic schemas.
3. Inspect enum values for:
   - subscription plan;
   - subscription status;
   - payment status;
   - currency if constrained.
4. Identify which existing endpoints support:
   - creating a subscription;
   - getting a customer's subscription;
   - creating a payment;
   - getting payments for a subscription;
   - updating subscription/payment status if such endpoints already exist.

Use actual endpoint paths and actual field names.

Do not invent routes.

If the backend does not currently expose a required create endpoint, report the missing endpoint before adding backend code.

---

# 2. Current domain relationship

The billing structure is conceptually:

```text
Customer
└── Subscription
    └── Payments
```

A payment belongs to a subscription.

A subscription belongs to a customer.

The frontend must preserve this relationship.

Do not allow a payment to be created without selecting an existing subscription.

---

# 3. Main UX requirement

For a selected customer, the operator should be able to:

```text
Select customer
→ inspect subscription
→ create subscription if none exists
→ inspect payments
→ create a new payment for that subscription
→ immediately see the new backend state
```

This replaces the need to manually create these test records through Swagger during normal development.

---

# 4. Add a Billing / Test Data section

Add a small section or modal accessible from the customer workspace.

Suggested names:

```text
Billing
Test billing data
Create subscription / payment
```

Do not create a separate large admin application.

Keep it integrated into the existing operations workspace.

---

# 5. Customer selection

The billing form must always operate on an explicitly selected customer.

Show clearly:

```text
Customer
Alice Brown
alice@example.com
Customer ID: 3
```

Do not allow the operator to accidentally create a subscription/payment for an invisible or implicit customer.

---

# 6. Create subscription

If the selected customer does not have a subscription, show:

```text
No subscription
[Create subscription]
```

The create form should use only fields supported by the existing backend schema.

Possible fields may include:

- customer ID;
- plan;
- status;
- seats;
- start date;
- other existing schema fields.

Do not assume all of these fields exist.

Read the backend schema and render only the real required/useful fields.

For enum values such as plan or status, use dropdown/select controls populated from the actual allowed values.

Do not hardcode invalid options.

---

# 7. Existing subscription

If the customer already has a subscription, show its real backend data.

Example:

```text
Pro Plan
Status: active
Seats: 10
Started: Dec 10, 2026
Subscription ID: 2
```

If the backend/business model only allows one subscription per customer, do not show a second "Create subscription" action unless the backend explicitly supports it.

If multiple subscriptions are supported, render them according to the actual API behavior.

Do not infer this from the UI; inspect the backend relationship/repository/service logic.

---

# 8. Create payment

For an existing selected subscription, add:

```text
[Create payment]
```

The form must use the actual PaymentCreate schema.

Likely useful fields may include:

- subscription ID;
- amount;
- currency;
- external ID;
- status, only if creation schema supports it.

Do not guess field names.

The subscription ID should normally be filled automatically from the selected subscription and not typed manually by the user.

Example UI:

```text
Create payment

Customer: Alice Brown
Subscription: Pro #3

Amount:   [ 80.00 ]
Currency: [ USD   ]
External ID: [ optional/generated ]

[Create payment]
```

---

# 9. External ID

If `external_id` is required by the backend:

- allow the operator to enter one; or
- generate a safe unique development value in the frontend only if this matches backend expectations.

Suggested development pattern:

```text
manual_<timestamp>
```

But inspect current backend behavior first.

If the backend already generates or permits a nullable external ID, do not add unnecessary frontend generation.

---

# 10. Payment status

Do not duplicate backend business rules.

If `PaymentCreate` always creates a payment with a backend-defined default status, let the backend do that.

Do not send arbitrary statuses unless the existing API explicitly supports them.

For test scenarios requiring failed/refunded/cancelled payments, use an existing update endpoint only if one already exists and is appropriate.

If there is no safe existing endpoint, do not add random status mutation controls just for convenience.

---

# 11. Payment list

After creation, immediately refresh the subscription payment list.

Display:

- payment ID;
- amount;
- currency;
- status;
- external ID;
- date/time if available.

Example:

```text
#4
80.00 USD
paid
Dec 15, 2026
```

The operator should be able to select the payment for use in the existing AI chat workflow.

---

# 12. Use in AI chat

For each payment, add a convenience action such as:

```text
Use in chat
```

This must only prefill the AI chat input.

Example generated text:

```text
Alice at alice@example.com wants a refund for payment #4 for 80 USD.
Handle it according to company policy.
```

Do not execute any refund directly from this button.

The AI/backend still decides the correct workflow.

---

# 13. Suggested development scenarios

## A. Automatic refund test

```text
Create/select customer
→ create active subscription
→ create confirmed/paid payment for 80 USD
→ use payment in AI chat
→ request refund
→ AI/backend processes automatic refund
```

Expected final state:

```text
Payment = refunded
Request = resolved
No approval
```

## B. Human approval test

```text
Create/select customer
→ create subscription
→ create paid payment for 700 USD
→ use payment in AI chat
→ request refund
```

Expected state before human action:

```text
Payment = paid
Request = open
Task = open
Approval = pending
```

Then approve/reject using the existing frontend approval controls.

## C. Failed payment test

Only support this workflow if the backend already exposes a legitimate way to create/update a payment into a failed state.

Then test:

```text
Payment = failed
→ ask AI to refund it
→ no refund should execute
```

Do not add frontend-only fake state.

---

# 14. Refresh behavior

After creating a subscription:

1. refetch customer subscription data;
2. update the selected customer's billing panel.

After creating a payment:

1. refetch payment list;
2. update payment counters/tabs;
3. keep the customer selected.

Do not manually fabricate returned records if the backend can refetch them.

---

# 15. Validation

Frontend validation should only cover basic input quality:

- amount must be positive;
- required fields cannot be empty;
- numeric fields must be valid numbers.

Backend remains responsible for business validation.

Display backend errors cleanly.

Example:

```text
Could not create subscription:
Customer already has an active subscription.
```

Do not hide useful backend validation messages.

---

# 16. API structure

Reuse the existing frontend API layer.

Suggested functions, only if supported by real backend endpoints:

```ts
createSubscription(...)
getSubscriptionForCustomer(...)
createPayment(...)
getPaymentsForSubscription(...)
```

Do not create duplicate functions if equivalent API helpers already exist.

---

# 17. TypeScript types

Use the actual backend schemas.

Do not manually invent simplified shapes if the repository already clearly defines the response structures.

Keep create payload types separate from response types when useful.

Example conceptually:

```ts
SubscriptionCreate
Subscription
PaymentCreate
Payment
```

But use the actual field structure.

---

# 18. UI placement

Preferred approach:

Inside the existing customer area, add actions such as:

```text
Customer details
Subscription
[Create subscription]

Payments
[Create payment]
```

Alternatively use small modals.

Do not create a full separate billing dashboard unless necessary.

The main frontend should remain one operations workspace.

---

# 19. Development-only positioning

This feature is primarily intended to replace Swagger for creating local test billing data.

Label it subtly if useful:

```text
Development tools
Test billing data
```

Do not make it look like an end-user checkout/payment gateway.

This project is not implementing real payment processing.

The frontend is only creating backend records used by the pet-project business workflow.

---

# 20. Important clarification: this is not real payment processing

Do not implement:

- Stripe;
- card forms;
- payment provider integrations;
- checkout;
- bank details;
- real money movement.

"Create payment" means:

```text
Create a Payment domain record through the existing backend API
```

exactly like the records previously created manually through Swagger.

---

# 21. Security

Do not expose:

- database credentials;
- OpenRouter keys;
- Langfuse secret keys;
- PostgreSQL connections.

All data creation must go through FastAPI.

---

# 22. Do not add AI tools for this task

This frontend extension is for manual test-data creation.

Do not add:

```text
create_subscription
create_payment
```

as AI tools unless separately requested.

The manual frontend action and AI agent responsibilities should remain separate.

---

# 23. Definition of done

This extension is complete when:

- a customer can be selected;
- the customer's current subscription is visible;
- a subscription can be created through the UI if supported;
- a payment can be created for that subscription;
- the new payment immediately appears in the UI;
- different customers can receive their own separate subscription/payment records;
- a created payment can be selected or inserted into AI chat;
- no mock data is used;
- no real payment gateway is introduced;
- all API calls use existing FastAPI endpoints;
- TypeScript build succeeds.

---

# 24. Final validation

Verify manually with at least two different customers.

Example:

```text
Customer A
→ subscription A
→ payment 80 USD

Customer B
→ subscription B
→ payment 700 USD
```

Confirm that payments are associated with the correct subscription/customer and do not appear under the wrong customer.

Then run:

```bash
npm run build
```

Fix all frontend errors.

Do not run expensive AI evaluation suites just to validate manual billing record creation.

---

# 25. Final response expected from Codex

After implementation, report briefly:

1. which frontend files changed;
2. which existing backend endpoints are used for subscription/payment creation;
3. whether any backend endpoint was missing and had to be added;
4. how to create a subscription from the UI;
5. how to create a payment from the UI;
6. which two-customer scenario was manually verified.

Implement this extension directly in the existing frontend and reuse the current design.
