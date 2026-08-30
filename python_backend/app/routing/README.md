# Epic 10 — Routing & Transportation Planning (Module M10)

Multi-leg intermodal route optimisation, drayage VRP, guarded dynamic re-routing and
slot/appointment booking. This document covers **what this epic delivers** and how to
run it.

## Stories delivered

| Story | What it does | Main endpoints |
|-------|--------------|----------------|
| R-1001 | Multi-objective intermodal route optimisation over a cost/time/reliability/capacity network; returns cheapest / fastest / most-reliable / balanced options with their basis; chosen route recorded with reason (incl. overrides) | `POST /routing/optimise`, `POST /routing/plans/{id}/choose` |
| R-1002 | Drayage / first-last-mile VRP with time windows, capacity and driver hours; plan becomes dispatchable trips with per-stop ETA; acceptance tracked | `POST /routing/vrp/plan`, `POST /routing/vrp/trips/{id}/status` |
| R-1003 | Guarded dynamic re-routing: a disruption triggers a proposal stating what changed / cost / saves / risk; **human approval mandatory**, no autonomous execution; rejections keep their reason | `POST /routing/reroute/propose`, `POST /routing/reroute/{id}/decide` |
| R-1004 | Slot/appointment booking under facility capacity; holds an intended slot where a facility does not integrate; rescheduling; per-facility queue-time evidence | `POST /routing/slots`, `POST /routing/slots/book`, `GET /routing/facilities/{id}/queue-stats` |

## Data model (new tables)

Tenant-scoped with the standard row-level-security isolation policy; created by the
migration `..._add_routing_transportation_tables.py`.

- `transport_legs` — the network model (from/to node, mode, cost, transit, reliability,
  capacity). Global legs allowed (tenant_id NULL, readable by all).
- `routing_plans` / `route_options` — a route request and its distinct options.
- `vrp_plans` / `vrp_trips` — a VRP run and its dispatchable trips.
- `reroute_proposals` — guarded re-routing proposals with approval state.
- `slot_inventories` / `slot_bookings` — facility slot capacity and bookings/holds.

Shared tables referenced (not modified): `node_master`, `shipments`, `tenants`, `users`.

## Solvers — what the sheet specifies vs what we implemented

The sheet's AI/ML register names OR-Tools for routing and VRP, guarded RL for
re-routing, and deterministic slotting.

| Story | Sheet (A-code) | Implemented — primary | Fallback |
|-------|----------------|-----------------------|----------|
| R-1001 | A-28: OR-Tools route optimisation; deterministic solver, not a learned policy | Deterministic multi-objective graph search (Dijkstra per objective) behind a **pluggable solver interface** | same (single deterministic engine) |
| R-1002 | A-29: VRP with time windows (OR-Tools) | **OR-Tools** VRPTW (capacity + time-window + driver-hour dimensions) | deterministic nearest-neighbour + 2-opt |
| R-1003 | A-30: guarded RL, offline policy, distribution checks, mandatory human approval | Deterministic rule-based re-optimisation + distribution check + **mandatory human approval**; RL recorded as a future `policy_source` | rule-based is the shipped path |
| R-1004 | A-31: slot allocation under constraints; deterministic where APIs exist | Deterministic capacity-constrained allocation; intended-slot hold where a facility does not integrate | same |

Everything sits behind the typed solver interface in `solver/factory.py`, so the
solver can change without touching the domain (exactly what R-1001 asks for). The
VRP uses OR-Tools when installed and transparently falls back to the deterministic
heuristic otherwise, so a box without OR-Tools still produces a plan.

### On the "guarded RL" for R-1003

A-30 specifies a guarded reinforcement-learning recommender. It is intentionally **not
shipped as the active policy** yet: the story itself mandates a deterministic
rule-based fallback and mandatory human approval, and an offline RL policy needs real
accept/reject history to train. We ship the deterministic rule-based path (which is
the required fallback), enforce human approval architecturally, and store rejection
reasons as the training signal a future policy would use. `policy_source` records
which path produced a proposal.

## Running it locally

```bash
python seed_routing_dummy.py        # dummy tenant, nodes, network legs; runs an optimise/VRP/slot demo
# then, authenticated as a user in the dummy tenant:
#   POST /routing/optimise           {origin_node_id, dest_node_id, cargo_units}
#   POST /routing/vrp/plan           {depot_node_id, window, fleet, stops}
#   POST /routing/reroute/propose    {routing_plan_id, disruption}
#   POST /routing/reroute/{id}/decide {approve, rejection_reason?}
```

## Dummy data used (please note for hand-off)

The rate/contract repository (E1-S5) and schedules (E9) that feed real routing are not
all available yet, so:

1. `seed_routing_dummy.py` seeds a dummy tenant (`ROUTE_DEMO`), a handful of nodes
   with coordinates, and a small set of transport legs, then runs a route
   optimisation, a VRP plan and a slot booking end to end.
2. Reliability and cost on the seeded legs are illustrative values, not real
   contracted rates. Replace `transport_legs` content with the rate repository when
   E1-S5 lands.

No shared table schema is changed — this epic only reads `node_master`/`shipments`.

## Security notes

- All routing tables enforce tenant isolation via row-level security.
- `reroute_proposals` can never be auto-executed: a proposal only advances to
  APPROVED/REJECTED through an authenticated user, by architectural decision.

## Follow-ups / not yet done

- Wire real rates (E1-S5) and schedules (E9) into `transport_legs` when available.
- OSRM/Valhalla road-distance matrix (we use great-circle distance at a road-speed
  factor); swap in a real matrix behind the same solver interface.
- Offline-trained guarded RL policy for R-1003 once accept/reject history exists.
- BFF and web-console surfaces (tenant-administrator view).
- Unit tests and audit-log writes.
