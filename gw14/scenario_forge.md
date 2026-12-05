# Scenario Forge Analysis: GW14

**Total Scenarios Evaluated:** 5 (5 Successful)

## Temporal Stability Matrix

| Surname | Position | Team | Price | EXP:0.00 | EXP:0.25 | EXP:0.50 | EXP:0.75 | EXP:1.00 | Robustness | Classification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Verbruggen | GKP | Brighton | 4.8 | . | [X]* | [X]* | [X]* | [X]* | 80% | HORIZON |
| Trafford | GKP | Leeds | 5.1 | [X]* | . | . | . | . | 20% | PUNT |
| Hill | DEF | Bournemouth | 5.8 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| De Cuyper | DEF | Brighton | 5.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Van Hecke | DEF | Spurs | 5.3 | . | . | [X]* | [X]* | [X]* | 60% | HORIZON |
| Muharemović | DEF | Leeds | 5.3 | [X]* | [X]* | . | . | . | 40% | PUNT |
| Bogle | DEF | Leeds | 4.9 | [X]* | . | . | . | . | 20% | PUNT |
| Davis | DEF | Ipswich Town | 4.0 | . | [b] | [b] | . | . | 0% | UNSELECTED |
| Thomas | DEF | Coventry City | 4.0 | . | . | . | [b] | [b] | 0% | UNSELECTED |
| Wirtz | MID | Liverpool | 7.8 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Tavernier | MID | Bournemouth | 6.9 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Barnes | MID | Newcastle | 6.2 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Groß | MID | Brighton | 6.4 | . | [X]* | [X]* | [X]* | [X]* | 80% | HORIZON |
| Rudoni | MID | Coventry City | 5.0 | [b] | . | . | . | . | 0% | UNSELECTED |
| Haaland | FWD | Man City | 15.7 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Evanilson | FWD | Bournemouth | 6.7 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| McBurnie | FWD | Hull City | 5.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |

*Legend:* `[X]` = Unanimous Starter | `[X]*` = Starting Alteration | `[b]` = Bench | `.` = Unselected

*Diff-First Noise Suppression:* Filtered 3 static bench players (Kinsky, O'Shea, Slater).

## Strategic Asset Classification

- **The Immortals (8 Locks):** Barnes, De Cuyper, Evanilson, Haaland, Hill, McBurnie, Tavernier, Wirtz
- **The Horizon-Dependents (3 Assets):** Groß, Van Hecke, Verbruggen
- **The Pure Punts (3 Assets):** Bogle, Muharemović, Trafford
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
