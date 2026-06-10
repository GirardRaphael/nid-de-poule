# Architecture and Extension Guide

## Backend Boundaries

- `core/config.py` owns environment configuration.
- `core/status.py` is the authoritative pothole lifecycle and active-status policy.
- `schemas/` validates external API input. Do not accept untyped request dictionaries.
- `services/` contains business calculations and mutates a SQLAlchemy session without
  committing it.
- `routes/` define transaction boundaries and commit once after all related changes.
- `alembic/` is the only supported production schema-upgrade mechanism.

When adding a state-changing feature, update the domain service, recalculate the
affected road in the same transaction, and add a workflow test.

## Confidence and Voting

`add_or_update_confirmation` enforces one current observation per device and pothole.
The database unique constraint is the final concurrency guard. Confidence is derived
from the current unique observations, so replacing a vote cannot inflate the score.

Authentication can later replace the local device identifier without changing the
uniqueness contract. A migration should map `user_id` to the authenticated subject.

## Road and Repair Analytics

Road damage uses active potholes only. Repair quality is derived from repair history:

- recurrence carries the largest penalty;
- a known lifespan below 30 days adds a smaller penalty;
- roads without repair history remain at 100 because quality is unknown, not failed.

If the scoring model changes, preserve the raw repair facts and update only the
derived calculation plus its tests.

## Frontend Safety

`app.js` creates user-content nodes with `textContent`. Do not replace this with HTML
template interpolation. Leaflet marker HTML is static and contains only a bounded
numeric severity value.

The frontend keeps no privileged identity. Its local device UUID is an anti-duplicate
mechanism, not authentication. Production abuse controls should add server-issued
identity, rate limits, and moderation.

## UI Extension Points

- Add photos through a signed upload endpoint; store only the resulting URL.
- Add a road-detail panel by consuming `GET /roads/{id}`.
- Add municipal acknowledgement controls on top of escalation logs.
- Add service-worker caching only after defining stale-data and offline-submission
  conflict behavior.
- Add clustering when active marker volume makes individual Leaflet markers costly.

## Known Deferred Production Work

- Authenticated accounts and municipality roles.
- Server-side rate limiting and moderation queues.
- Managed object storage for photos.
- Error monitoring, structured request IDs, and production metrics.
- A formal end-to-end browser suite in CI.
