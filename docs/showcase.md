# Portfolio showcase

Repository: scopeledger
Description: Full-stack project change management workspace with Tailwind CSS, Python, SQLite, budget tracking and approval history.
Topics: tailwindcss, python, sqlite, javascript, rest-api, full-stack, project-management, dashboard, software-testing

## LinkedIn draft (review before publishing)

Scope changes are inevitable. Losing track of their cost shouldn't be.

ScopeLedger is a full-stack workspace for managing project change requests, estimated costs and approval decisions. It brings the original project budget, approved changes and pending requests into one dashboard.

The application uses Python, SQLite, JavaScript and locally compiled Tailwind CSS. It includes transactional status changes, decision history, validated REST endpoints, CSV exports and responsive layouts. All 15 backend tests passed, and the core browser workflow passed using an in-process WSGI bridge.

GitHub: [published repository URL]
Live demo: [verified deployed URL, or omit]

#FullStackDevelopment #Python #TailwindCSS #SQLite #WebDevelopment #SoftwareEngineering

## Carousel
1. Scope changes shouldn't become unpaid work. (cover)
2. Scattered approvals and estimates create budget uncertainty. (problem)
3. One workspace for scope, cost and decisions. (dashboard)
4. Draft → submitted → approved/rejected. (workflow)
5. Original budget + approved changes = revised budget. (budget)
6. Python, SQLite, JavaScript and Tailwind CSS. 15 backend tests passed. (engineering)
7. Explore ScopeLedger. Add published links to the caption. (CTA)

## 45-second demo
0–7s: Show dashboard and original/revised budgets.
7–17s: Create a draft request with hours and hourly rate.
17–30s: Submit and record approval, then show updated totals.
30–40s: Open decision history and export CSV.
40–45s: Show mobile layout and GitHub repository.

## Cover and thumbnails
Use docs/dashboard.png on a navy background with the title “ScopeLedger — Every change accounted for.” Crop for a 1200×627 LinkedIn cover or 1280×640 GitHub social preview. Use the request-detail and mobile images for supplementary slides.

## Portfolio description
ScopeLedger is a full-stack scope change management application featuring a responsive Tailwind CSS dashboard, validated Python REST API, SQLite persistence, transactional approval workflow, budget impact calculations, decision history and CSV exports.

## Interview preparation
1. Why integer cents? Avoid binary floating-point rounding in monetary calculations; validate Decimal input at the server boundary.
2. How do you prevent invalid approvals? A server-side state transition map rejects illegal transitions with HTTP 409. Status and event update occur in the same SQLite transaction.
3. Why Tailwind @apply? Reuse utility primitives inside semantic component selectors, retain custom brand tokens and ship static CSS without a CDN.
4. What are the scaling limitations? SQLite serializes writes; project detail loads all associated requests. Larger installations need pagination, indexed aggregate queries and potentially PostgreSQL.
5. Is it production-ready? No. The single-operator prototype needs authentication, authorization, tenant isolation and durable hosting before real client use.
