# Superseded diagnostic pointer

The immutable run `r20-sol-sufficiency-20260909T1700/` is retained for audit
history but must not support a paper claim. Its entity-fixture report computed
`C_W` with a per-edge time difference rather than the canonical alert-relative
allowed-node definition used by Reviewer-1.3's factorial. The run manifest and
payload remain byte-unchanged.

Use the later corrected run `r21-sol-sufficiency-20260909T1720/`, which imports
the production `_alert_time_allowed_nodes` implementation and has a regression
test binding `C_W_edges_total=2818` and `window_drop_total=450`.
