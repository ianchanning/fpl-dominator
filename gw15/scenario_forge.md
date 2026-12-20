# Scenario Forge Analysis: GW15

**Total Scenarios Evaluated:** 5 (5 Successful)

## Temporal Stability Matrix

| Surname | Position | Team | Price | EXP:0.00 | EXP:0.25 | EXP:0.50 | EXP:0.75 | EXP:1.00 | Robustness | Classification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Verbruggen | GKP | Brighton | 4.8 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Woodman | GKP | Liverpool | 3.9 | [b] | . | . | [b] | [b] | 0% | UNSELECTED |
| Forster | GKP | Bournemouth | 3.9 | . | [b] | [b] | . | . | 0% | UNSELECTED |
| De Cuyper | DEF | Brighton | 5.7 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Vuskovic | DEF | Brighton | 5.4 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Hall | DEF | Newcastle | 5.2 | [X]* | [X]* | [X]* | . | . | 60% | PUNT |
| Ajer | DEF | Brentford | 4.6 | . | . | . | [X]* | [X]* | 40% | HORIZON |
| B.Fernandes | MID | Man Utd | 11.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Wirtz | MID | Liverpool | 8.0 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Gibbs-White | MID | Nott'm Forest | 7.9 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Tavernier | MID | Bournemouth | 7.0 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Barnes | MID | Newcastle | 6.4 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Haaland | FWD | Man City | 15.8 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| McBurnie | FWD | Hull City | 5.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |

*Legend:* `[X]` = Unanimous Starter | `[X]*` = Starting Alteration | `[b]` = Bench | `.` = Unselected

*Diff-First Noise Suppression:* Filtered 3 static bench players (Egan, Kusi-Asare, O'Shea).

## Strategic Asset Classification

- **The Immortals (10 Locks):** B.Fernandes, Barnes, De Cuyper, Gibbs-White, Haaland, McBurnie, Tavernier, Verbruggen, Vuskovic, Wirtz
- **The Horizon-Dependents (1 Assets):** Ajer
- **The Pure Punts (1 Assets):** Hall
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
