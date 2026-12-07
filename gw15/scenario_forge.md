# Scenario Forge Analysis: GW15

**Total Scenarios Evaluated:** 5 (5 Successful)

## Temporal Stability Matrix

| Surname | Position | Team | Price | EXP:0.00 | EXP:0.25 | EXP:0.50 | EXP:0.75 | EXP:1.00 | Robustness | Classification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Verbruggen | GKP | Brighton | 4.8 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| De Cuyper | DEF | Brighton | 5.7 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Vuskovic | DEF | Brighton | 5.4 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Gabriel | DEF | Arsenal | 8.2 | [X]* | [X]* | [X]* | [X]* | . | 80% | PUNT |
| Van Hecke | DEF | Spurs | 5.3 | [X]* | [X]* | [X]* | . | . | 60% | PUNT |
| Hall | DEF | Newcastle | 5.2 | [X]* | . | . | . | . | 20% | PUNT |
| Ajer | DEF | Brentford | 4.6 | . | . | . | . | [X]* | 20% | HORIZON |
| Thomas | DEF | Coventry City | 4.0 | . | . | [b] | [b] | [b] | 0% | UNSELECTED |
| Egan | DEF | Hull City | 3.9 | . | [b] | . | [b] | [b] | 0% | UNSELECTED |
| Wirtz | MID | Liverpool | 8.0 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Barnes | MID | Newcastle | 6.4 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Gibbs-White | MID | Nott'm Forest | 7.9 | . | [X]* | [X]* | [X]* | [X]* | 80% | HORIZON |
| Tavernier | MID | Bournemouth | 7.0 | . | [X]* | [X]* | [X]* | [X]* | 80% | HORIZON |
| Rudoni | MID | Coventry City | 5.1 | [X]* | . | . | . | . | 20% | PUNT |
| Belloumi | MID | Hull City | 5.1 | [b] | . | . | . | . | 0% | UNSELECTED |
| Haaland | FWD | Man City | 15.8 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| McBurnie | FWD | Hull City | 5.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Evanilson | FWD | Bournemouth | 6.8 | . | . | . | [X]* | [X]* | 40% | HORIZON |
| Kusi-Asare | FWD | Fulham | 4.2 | [b] | [b] | [b] | . | . | 0% | UNSELECTED |

*Legend:* `[X]` = Unanimous Starter | `[X]*` = Starting Alteration | `[b]` = Bench | `.` = Unselected

*Diff-First Noise Suppression:* Filtered 2 static bench players (Kinsky, Slater).

## Strategic Asset Classification

- **The Immortals (7 Locks):** Barnes, De Cuyper, Haaland, McBurnie, Verbruggen, Vuskovic, Wirtz
- **The Horizon-Dependents (4 Assets):** Ajer, Evanilson, Gibbs-White, Tavernier
- **The Pure Punts (4 Assets):** Gabriel, Hall, Rudoni, Van Hecke
- **The Fringe / Volatile (0 Assets):** None

## Weight Registry (Source of Truth)

```text
--- WEIGHT REGISTRY (SOURCE OF TRUTH) ---
EXP:0.00  -> [1.00, 0.00, 0.00, 0.00, 0.00]
EXP:0.25  -> [1.00, 0.25, 0.06, 0.02, 0.00]
EXP:0.50  -> [1.00, 0.50, 0.25, 0.12, 0.06]
EXP:0.75  -> [1.00, 0.75, 0.56, 0.42, 0.32]
EXP:1.00  -> [1.00, 1.00, 1.00, 1.00, 1.00]
```
