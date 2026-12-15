# AI Customer Operations Platform — Frontend Implementation Specification

## Goal

Build a complete but intentionally simple educational frontend for the existing **AI Customer Operations Platform** backend.

The frontend must demonstrate the real behavior of the backend and AI system, not simulate it.

The application should make it easy to see:

- customers;
- subscriptions;
- payments;
- support/business requests;
- tasks;
- approvals;
- AI chat;
- automatic refunds;
- human-review refund flows;
- final backend state after approve/reject actions.

This is a pet project for demonstrating **Backend + AI architecture**, so the frontend should be clean and usable but not overengineered.

---

# 1. Important constraints

## Do not redesign the backend

Before implementing frontend API calls:

1. Inspect the existing FastAPI routers.
2. Inspect the existing Pydantic request/response schemas.
3. Use the **actual existing endpoints and field names**.
4. Do not invent endpoint paths.
5. Do not invent response fields.
6. Do not create duplicate backend endpoints if equivalent endpoints already exist.

If some frontend feature cannot be implemented because the backend has no suitable endpoint, clearly report what endpoint is missing before modifying backend code.

The frontend must adapt to the existing backend, not the other way around.

---

# 2. Existing backend domain

The backend currently works with these entities:

- Customer
- Subscription
- Payment
- Request
- Task
- Approval
- User

Relationships conceptually look like:

```text
Customer
├── Requests
│   ├── Tasks
│   └── Approvals
└── Subscription
    └── Payments
```

The AI agent also uses these entities and creates/updates some of them through backend tools.

---

# 3. Important AI behavior

There is one public AI endpoint:

```text
POST /ai/answer
```

Use the exact request/response schemas already present in the backend.

The AI can perform operations such as:

- find a customer;
- inspect a subscription;
- inspect payments;
- search company knowledge/policies;
- create a request;
- create a refund review task;
- create a pending approval;
- automatically execute an eligible refund.

The frontend must never fake these actions.

All displayed state must come from backend API responses.

---

# 4. Refund workflows that the frontend must demonstrate

## Automatic refund

```text
Customer asks for refund
→ AI checks customer/payment/policy
→ AI creates Request
→ backend validates refund
→ eligible refund <= automatic limit
→ refund executes automatically
→ Payment becomes refunded
→ Request becomes resolved
→ no Task
→ no Approval
```

The UI should make the final state obvious.

## Human approval refund

```text
Customer asks for larger refund
→ AI checks customer/payment/policy
→ Request created
→ review Task created
→ Approval created with pending status
→ Payment remains paid
→ human presses Approve or Reject
```

### Approve

Expected backend behavior:

```text
Approval → approved
Payment → refunded
Request → resolved
Task → done
```

### Reject

Expected backend behavior:

```text
Approval → rejected
Payment → remains unchanged
Task → done
```

Do not implement refund execution in frontend logic.

The frontend only calls the backend approve/reject endpoints.

The backend remains the source of truth.

---

# 5. Frontend stack

Use:

- React
- TypeScript
- Vite
- native `fetch` unless there is a strong reason to add another library
- plain CSS or a small/simple styling approach

Avoid unnecessary dependencies.

Do not use:

- Next.js
- Redux
- complex state-management frameworks
- authentication libraries
- large UI frameworks unless already installed
- fake/mock backend data in the finished implementation

---

# 6. No authentication

Do not implement:

- login;
- registration;
- roles;
- permissions UI;
- JWT handling;
- user sessions.

This frontend is an internal educational/demo workspace.

---

# 7. Overall application layout

Create a desktop-oriented operations workspace.

Suggested structure:

```text
┌──────────────────────────────────────────────────────────────┐
│ AI Customer Operations                                      │
│ Internal Operations Workspace                               │
├───────────────┬────────────────────────┬─────────────────────┤
│ Customers     │ AI Chat                │ Current Case        │
│               │                        │ / Entity Details    │
│ Alice Brown   │ User message           │                     │
│ John Smith    │ AI response            │ Request             │
│ ...           │                        │ Task                │
│               │                        │ Approval            │
│               │                        │ Payment             │
├───────────────┴────────────────────────┴─────────────────────┤
│ Payments | Requests | Tasks | Approvals                     │
└──────────────────────────────────────────────────────────────┘
```

It does not need to match this pixel-for-pixel.

The main requirement is that the user can understand the whole workflow from one workspace.

---

# 8. Main sections

## 8.1 Customers panel

Show a list of customers.

For each customer show useful available fields such as:

- name;
- email;
- company;
- ID.

Use only fields that actually exist in backend schemas.

Clicking a customer should set it as the selected customer.

The selected customer should control the details shown in the other panels when appropriate.

Include:

- loading state;
- empty state;
- error state.

## 8.2 Customer details

When a customer is selected, display their main information.

Also show their subscription if available.

Useful example:

```text
Customer
Alice Brown
alice@example.com

Subscription
Pro
Active
```

Again: use actual backend fields.

## 8.3 Payments

Display payments for the selected customer's subscription.

Show useful fields such as:

- payment ID;
- amount;
- currency;
- status;
- external ID;
- created date if available.

Statuses should be visually distinguishable.

Examples:

```text
paid
refunded
failed
cancelled
```

Do not hardcode statuses that do not exist in backend enums.

A payment should be selectable so the operator can easily reference it while using AI chat.

If useful, add a small action:

```text
Use in chat
```

which only inserts human-readable text into the chat input.

It must not directly perform financial operations.

---

# 9. AI Chat

The chat is central, but not the whole application.

Provide:

- message history for the current browser session;
- user messages;
- assistant messages;
- loading state;
- error state;
- textarea;
- Send button.

Use:

```text
POST /ai/answer
```

The response should display:

- AI answer;
- status;
- approval ID if returned.

If AI response indicates that approval is required, visually highlight it.

Example:

```text
Human approval required
Approval #7
```

Do not create another AI endpoint.

Do not implement fake streaming unless backend already supports streaming.

---

# 10. Suggested quick actions

Add a few convenience buttons that only prefill the chat input.

Examples:

```text
Show customer payments
Explain refund policy
Refund selected payment
Check selected customer
```

These are not API actions themselves.

They should insert natural-language prompts into the AI input.

Example:

```text
Alice at alice@example.com wants a refund for payment #123.
Handle it according to company policy.
```

The AI/backend still decides what actions to perform.

---

# 11. Requests section

Display real Requests from the backend.

Use the actual request endpoint(s).

Show fields that exist, such as:

- ID;
- customer;
- type/category if available;
- title;
- description;
- status;
- created timestamp.

Selecting a request should show its related information in the details panel.

If backend supports filtering by customer, use it.

Otherwise use the existing supported endpoint and filter client-side only when reasonable.

Do not add a new backend endpoint just for convenience without first checking existing routes.

---

# 12. Tasks section

Display real Tasks.

Useful information:

- ID;
- request ID;
- title;
- status;
- assigned user if available.

Important refund-review tasks should be clearly visible.

Example:

```text
Review refund request
Status: open
```

After approval/rejection the UI must refresh so changes such as:

```text
open → done
```

become visible.

---

# 13. Approvals section

This is one of the most important frontend sections.

Display approvals from the backend.

Show:

- approval ID;
- request ID;
- action type;
- status;
- amount or action details if available;
- reason if available.

For a pending approval show:

```text
Approve
Reject
```

buttons.

These buttons must call the actual existing backend approval/rejection endpoints.

Do not reproduce approval business logic in frontend.

After either action:

1. wait for backend response;
2. refresh approvals;
3. refresh tasks;
4. refresh requests;
5. refresh relevant payment data;
6. show the resulting state.

---

# 14. Current case / details panel

Create a panel that helps explain what happened.

If a request, task, approval, payment, or customer is selected, show its raw/useful details.

For a refund case it should be possible to see something like:

```text
Request #12
Status: open

Task #2
Review refund request
Status: open

Approval #7
Refund
Status: pending

Payment #18
713.42 USD
Status: paid
```

After human approval, the same panel should clearly show:

```text
Request #12
Status: resolved

Task #2
Status: done

Approval #7
Status: approved

Payment #18
Status: refunded
```

This visualization is important because the project is meant to demonstrate the backend + AI workflow.

---

# 15. Bottom tabs / operational lists

Create tabs or navigation for:

```text
Payments
Requests
Tasks
Approvals
```

Do not make separate complex pages unless it significantly improves the implementation.

A single workspace is preferred.

---

# 16. Data refresh behavior

The application must refresh state after mutating operations.

At minimum after:

- AI request completion;
- approval;
- rejection.

Refresh relevant data instead of assuming what changed.

Example:

```text
AI returns "refund completed"
```

Frontend must not manually set:

```text
payment.status = refunded
```

Instead refetch the payment/list from backend.

Backend is the source of truth.

---

# 17. Loading and error handling

Every API-driven area should have a reasonable:

- loading state;
- empty state;
- error state.

Do not crash the whole application because one section failed.

For example:

```text
Could not load approvals.
```

is preferable to a blank screen.

---

# 18. API layer

Create a small API layer.

Suggested structure:

```text
src/
├── api/
│   ├── client.ts
│   ├── ai.ts
│   ├── customers.ts
│   ├── subscriptions.ts
│   ├── payments.ts
│   ├── requests.ts
│   ├── tasks.ts
│   └── approvals.ts
```

But only create files that are actually useful.

Do not split tiny one-line functions into excessive architecture.

Use a shared base URL, preferably through Vite environment variables:

```text
VITE_API_URL=http://localhost:8000
```

Example:

```ts
const API_URL =
  import.meta.env.VITE_API_URL ??
  "http://localhost:8000";
```

---

# 19. TypeScript types

Derive frontend types from actual backend Pydantic schemas.

Suggested organization:

```text
src/types/
├── ai.ts
├── customer.ts
├── subscription.ts
├── payment.ts
├── request.ts
├── task.ts
└── approval.ts
```

Again, do not over-split if unnecessary.

Do not guess backend fields.

---

# 20. Suggested component structure

Keep it understandable.

Example:

```text
src/
├── api/
├── components/
│   ├── layout/
│   │   ├── Header.tsx
│   │   └── Workspace.tsx
│   ├── customers/
│   │   ├── CustomerList.tsx
│   │   └── CustomerDetails.tsx
│   ├── chat/
│   │   └── AIChat.tsx
│   ├── payments/
│   │   └── PaymentsList.tsx
│   ├── requests/
│   │   └── RequestsList.tsx
│   ├── tasks/
│   │   └── TasksList.tsx
│   ├── approvals/
│   │   └── ApprovalsList.tsx
│   └── case/
│       └── CaseDetails.tsx
├── types/
├── App.tsx
├── App.css
└── main.tsx
```

This is a guideline, not a requirement.

Do not create dozens of unnecessary wrapper components.

---

# 21. Styling

Aim for a clean internal SaaS/operations dashboard.

Visual direction:

- light background;
- white panels/cards;
- thin borders;
- restrained shadows;
- readable typography;
- compact operational layout;
- simple status badges;
- clear selected states.

Avoid:

- giant gradients;
- flashy landing-page design;
- excessive animations;
- glassmorphism;
- marketing-style hero sections.

This is an operations tool.

---

# 22. Status badges

Use clear badges for real backend statuses.

Examples:

```text
paid       neutral/blue
refunded   green
pending    orange
approved   green
rejected   red
open       blue/orange
resolved   green
done       green
failed     red
```

Map only statuses that actually exist.

Unknown statuses should still render safely.

---

# 23. CORS

Check the existing FastAPI application.

If CORS for the Vite development server is missing, add only the minimal development configuration necessary.

Typical Vite development origin:

```text
http://localhost:5173
```

Do not loosen production CORS unnecessarily.

---

# 24. Development environment

Expected local services:

```text
Frontend:
http://localhost:5173

Backend:
http://localhost:8000
```

Frontend environment file:

```text
frontend/.env
```

Example:

```text
VITE_API_URL=http://localhost:8000
```

Do not commit secrets.

The frontend does not need OpenRouter or Langfuse credentials.

All AI access remains server-side.

---

# 25. Important security rule

The frontend must never contain:

- OpenRouter API key;
- Langfuse secret key;
- database credentials;
- direct PostgreSQL access;
- direct Qdrant access.

Only call the FastAPI backend.

---

# 26. Do not duplicate backend business logic

Do not implement frontend conditions such as:

```ts
if (amount <= 100) {
  refundAutomatically();
}
```

This is forbidden.

The backend owns:

- refund eligibility;
- policy rules;
- automatic refund threshold;
- approval requirements;
- validation;
- financial state changes.

Frontend responsibilities are:

```text
display
input
API calls
refresh state
```

---

# 27. Main demonstration scenarios

The finished frontend should support these manual demonstrations.

## Scenario A — inspect a customer

```text
Select customer
→ see subscription
→ see payments
→ see requests/tasks/approvals
```

## Scenario B — ask policy question

```text
Ask AI:
"What is our refund policy?"

→ AI answers using RAG
→ no financial state is changed
```

## Scenario C — automatic refund

```text
Select customer/payment
→ ask AI to refund eligible low-value payment
→ AI/backend processes request
→ refresh data
→ Payment = refunded
→ Request = resolved
→ no Approval
```

## Scenario D — human approval refund

```text
Select high-value payment
→ ask AI for refund
→ Request appears
→ Task appears
→ Approval = pending
→ Payment remains paid
```

Then:

```text
Approve
→ Approval = approved
→ Task = done
→ Request = resolved
→ Payment = refunded
```

## Scenario E — reject refund

```text
Create another high-value refund case
→ Approval = pending
→ Reject
→ Approval = rejected
→ Task = done
→ Payment remains unchanged
```

## Scenario F — invalid request

Example:

```text
Ask AI to refund an already-refunded or failed payment
```

Expected frontend behavior:

- display AI explanation;
- no fake success;
- backend state remains unchanged.

---

# 28. UX detail: make AI actions visible

The user should be able to understand that AI is not just generating text.

After AI requests, show a subtle message such as:

```text
Backend state refreshed
```

Then visibly update Requests / Tasks / Approvals / Payments.

Do not fabricate a fake "AI thought process".

Do not display private chain-of-thought.

Only display observable actions and resulting backend state.

---

# 29. Optional activity summary

If easy to implement from existing API data, show a small summary like:

```text
Current customer

3 payments
2 requests
1 open task
1 pending approval
```

This is optional.

Do not add backend endpoints just to support this counter unless necessary.

---

# 30. Error behavior for AI/provider limits

The backend can sometimes return errors because the external LLM provider has rate limits.

The frontend should display a clean error message.

Example:

```text
AI service is temporarily unavailable.
Please try again later.
```

Do not expose giant raw stack traces in the UI.

It is fine to log useful technical information to the browser console during development.

---

# 31. Responsive behavior

Primary target is desktop.

Still ensure the app does not completely break on smaller screens.

On narrow screens panels may stack vertically.

No need for elaborate mobile design.

---

# 32. Implementation process

Follow this order.

## Step 1

Inspect backend:

- all FastAPI routers;
- route prefixes;
- HTTP methods;
- schemas;
- enum values;
- list/get endpoints;
- approve/reject endpoints.

Create a short internal mapping of:

```text
Frontend feature → existing backend endpoint
```

Do not ask the user for endpoint names that can be discovered from repository code.

## Step 2

Create Vite React TypeScript frontend if it does not already exist.

If a partial frontend already exists, reuse and improve it rather than recreating unnecessarily.

## Step 3

Implement API client and TypeScript types based on real backend schemas.

## Step 4

Implement base workspace layout.

## Step 5

Connect Customers + Subscription + Payments.

## Step 6

Connect AI Chat.

## Step 7

Connect Requests + Tasks + Approvals.

## Step 8

Implement Approve / Reject.

## Step 9

Refresh all relevant backend state after AI and human actions.

## Step 10

Polish UI and test the main scenarios.

---

# 33. Definition of done

The frontend is complete when:

- it runs with `npm run dev`;
- it talks to the real FastAPI backend;
- no backend data is mocked;
- customers are visible;
- subscriptions are visible;
- payments are visible;
- requests are visible;
- tasks are visible;
- approvals are visible;
- AI chat works;
- pending approval can be approved;
- pending approval can be rejected;
- backend state refreshes afterward;
- low-value refund flow is visible;
- high-value approval flow is visible;
- failed/invalid operations are shown correctly;
- TypeScript compiles;
- frontend build succeeds;
- no secrets are exposed;
- no unnecessary authentication exists;
- no business logic is duplicated in frontend.

---

# 34. Final validation

Before finishing, run:

```bash
npm run build
```

Fix all TypeScript/build errors.

Also run the backend lint/test commands already used by the repository when appropriate.

Do not run expensive AI evaluation suites unless necessary for frontend validation.

A small number of manual AI requests is enough.

---

# 35. Final response expected from Codex

After implementation, provide a concise summary containing:

1. files created/changed;
2. backend endpoints used;
3. any backend changes made, especially CORS;
4. how to start backend;
5. how to start frontend;
6. which scenarios were manually verified;
7. anything that could not be implemented because the backend lacks an endpoint.

Do not give a long tutorial.

Implement the frontend directly in the repository.
