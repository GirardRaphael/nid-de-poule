# Nid-de-poule Upgrade Plan

## Implementation Status

Implemented in the current upgrade:

- validated API schemas, centralized statuses, restricted CORS, and safe DOM rendering;
- Alembic migrations for fresh and legacy databases;
- one observation per device and pothole with vote replacement;
- active-only alerts and analytics;
- transactional report, confirmation, repair, recurrence, and escalation operations;
- repair recurrence and quality analytics;
- unified responsive Drive, Report, and Community interface;
- GPS, offline, API-error, empty, duplicate-report, and accessible interaction states;
- backend workflow/migration tests and CI.

Deferred production capabilities are documented in `ARCHITECTURE.md`.

## Product Goal

Build a trustworthy, mobile-first road hazard experience that lets drivers report,
verify, and avoid active potholes with minimal distraction. The app must distinguish
active hazards from repaired or disputed reports and explain what happened after
every user action.

## Success Measures

- A report can be submitted in three taps after location permission is granted.
- Repaired and invalid hazards never trigger route alerts.
- Duplicate votes from the same user do not alter confidence.
- All API input is validated and all user-generated content is rendered safely.
- Core reporting, confirmation, repair, route-alert, and dashboard flows have tests.
- Mobile UI meets WCAG 2.2 AA color, focus, touch-target, and screen-reader basics.

## Phase 0: Stabilize the Foundation

Priority: immediate

### Security and API contracts

- Replace untyped `dict` request bodies with Pydantic create/update schemas.
- Validate latitude, longitude, severity, status, action, and text lengths.
- Remove popup HTML interpolation of user content. Build DOM nodes and assign
  user-controlled values through `textContent`.
- Restrict CORS origins through environment configuration.
- Return consistent validation and server-error responses.

### Data integrity

- Introduce Alembic and replace startup-time schema mutation.
- Add a unique road constraint on normalized `(road_name, city)`.
- Add a unique confirmation constraint on `(pothole_id, user_id)`.
- Make confirmation writes idempotent or explicitly support changing a prior vote.
- Define one status state machine:
  `reported -> confirmed/disputed -> repaired -> reappeared`.
- Use transactions so confirmation, pothole, road, and repair changes commit together.

### Hazard correctness

- Define active statuses centrally and use the same rule in backend and frontend.
- Exclude repaired, fixed-reported, and sufficiently disputed records from active
  road damage, map markers, route counts, and driver alerts.
- Recalculate road repair metrics from repair records:
  total repairs, failed repairs, recurrence rate, average lifespan, and quality score.
- Recalculate road analytics after every report, confirmation, repair, and recurrence.

### Acceptance criteria

- Stored XSS payloads display only as text.
- Repeated votes by one user do not inflate confidence.
- Marking a pothole repaired removes it from active alerts and lowers road analytics.
- Existing databases upgrade through a tested migration.
- Dashboard repair-quality endpoints return values derived from repair history.

## Phase 1: Redesign the Core Mobile Experience

Priority: high

### Navigation and information hierarchy

- Replace the two duplicated HTML pages with one responsive application shell.
- Use three primary modes: `Drive`, `Report`, and `Community`.
- Keep route status, next hazard, GPS state, and network state visible but compact.
- Add a non-driving road-detail view for history, confidence, and repair outcomes.

### Drive mode

- Present one clear next-hazard card with distance, severity, confidence, and status.
- Use large touch targets and avoid modal prompts while the vehicle is moving.
- Defer confirmation prompts until the user has passed the hazard or stopped.
- Add mute, recenter, end-route, and alert-distance controls.
- Provide visual, text, and optional audio alerts without relying on color alone.

### Reporting flow

- Use a bottom sheet with detected road and GPS accuracy.
- Offer four plain-language severity choices with short impact descriptions.
- Allow optional photo and notes after the quick report is saved.
- Show optimistic progress, success confirmation, and retry behavior.
- Prevent accidental duplicate reports near an existing active pothole.

### Confirmation flow

- Replace ambiguous labels with `Still there`, `Not there`, `Repaired`, and
  `Worse again`.
- Explain how the vote changes confidence and status.
- Show when the current user already voted and allow one controlled update.

### Visual system

- Establish reusable color, spacing, type, elevation, radius, and motion tokens.
- Use a neutral map-first palette with severity colors reserved for hazards.
- Add consistent marker clusters, selected-marker states, skeleton loading, empty
  states, offline states, and actionable error messages.
- Correct the current text-encoding artifacts.

### Acceptance criteria

- Core flows work at 320 px width through desktop.
- Every interactive element is keyboard accessible and has a visible focus state.
- Touch targets are at least 44 by 44 CSS pixels.
- Loading, empty, permission-denied, offline, and API-error states are designed.
- No duplicated application logic remains between `index.html` and `map.html`.

## Phase 2: Trust, Community, and Operations

Priority: medium

- Add anonymous device identity or account authentication before enforcing one vote.
- Display report age, confirmation count, confidence rationale, and repair history.
- Add abuse controls, request throttling, and report moderation flags.
- Add municipality escalation status and acknowledgement timelines.
- Add dashboard filters by city, urgency, status, recurrence, and time range.
- Add privacy controls for precise location and image metadata.

## Phase 3: Quality and Release Engineering

Priority: required before public release

- Add pytest coverage for services and API routes.
- Add migration tests against a copy of an older SQLite schema.
- Add browser tests for report, route, alert, vote, repair, and XSS scenarios.
- Add linting, formatting, type checking, and CI.
- Add structured logs, health checks, error monitoring, and basic product analytics.
- Document local startup, configuration, database migration, and deployment.

## Recommended Delivery Sequence

1. Add schemas, migrations, status rules, and tests.
2. Fix XSS, duplicate voting, active-hazard filtering, and repair analytics.
3. Consolidate the frontend and establish the design system.
4. Rebuild Drive, Report, and Confirmation flows.
5. Add accessibility, offline/error handling, and browser verification.
6. Add identity, moderation, operational dashboard, and production observability.

## Release Gates

- Gate A: all Phase 0 acceptance criteria pass automatically.
- Gate B: mobile usability and accessibility review passes.
- Gate C: end-to-end tests pass on a clean database and a migrated database.
- Gate D: production configuration has restricted CORS, monitoring, backups, and
  rollback instructions.
