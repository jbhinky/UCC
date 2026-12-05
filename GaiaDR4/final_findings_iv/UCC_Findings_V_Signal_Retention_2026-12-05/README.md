# UCC Findings V — Fresh Signal-Retention Run

This package is a clean restart of the post-Findings-III computational continuation using:

`raw light τ → IF(μ_σ > λ_Δ, ⊕, ⊙^r)`

with `λ_Δ := (✧∇ / ✦Δ)` as the declared measurement form.

No fixed numerical qualification threshold is used by the Findings V executable. No prior finite-window clearance result is imported as a failure condition.

## Reproduce

Run:

```bash
python run.py
python run.py --compare
```

The runner splits scenario A into two disjoint source ranges only to keep individual execution segments bounded; all 33,748 scenario-A sources are included exactly once. Scenario B contains all 33,748 sources. The parts are deterministically merged before UOT auditing.

See `FINDINGS_V.md` for scope, equations, results and scientific boundaries.
