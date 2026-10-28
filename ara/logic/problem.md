# Problem

## Camera-ready integrity problem
A delayed independent bibliography audit may describe values from an older manuscript state. Applying every finding mechanically can reintroduce stale metadata or overwrite corrections already present in the current source.

## C027 scope
Reconcile every reported issue against the current `llncs_submit/main.tex`, correct only residual errors supported by authoritative public metadata, and rebuild all delivery artifacts without changing experiments, figures, tables, scientific claims, or reviewer-closure status.

## Acceptance criteria
- All 33 numeric citations match bibliography entries 1--33.
- Seven residual incorrect metadata values are replaced and regression-locked.
- Tectonic build exits 0, produces 18 pages, and reports zero `Overfull` boxes.
- Complete tests pass.
- The minimal ZIP contains exactly `main.tex`, `llncs.cls`, and `figures/image1.png` and compiles independently.
- README, handoff checklist, ledger, hashes, PDF, and ZIP agree on revision C027.
