# Scenario Forge Analysis: GW14

**Total Scenarios Evaluated:** 5 (5 Successful)

## Temporal Stability Matrix

| Surname | Position | Team | Price | EXP:0.00 | EXP:0.25 | EXP:0.50 | EXP:0.75 | EXP:1.00 | Robustness | Classification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Tzolakis | GKP | Hull City | 4.7 | . | [X]* | [X]* | [X]* | [X]* | 80% | HORIZON-DEPENDENT |
| Trafford | GKP | Leeds | 5.1 | [X]* | . | . | . | . | 20% | PURE PUNT |
| Steele | GKP | Brighton | 3.9 | [b] | . | . | . | [b] | 0% | UNSELECTED |
| Bentley | GKP | Coventry City | 3.9 | . | [b] | . | . | . | 0% | UNSELECTED |
| Woodman | GKP | Liverpool | 3.9 | . | . | [b] | [b] | . | 0% | UNSELECTED |
| Hill | DEF | Bournemouth | 5.8 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| De Cuyper | DEF | Brighton | 5.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Ajer | DEF | Brentford | 4.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Wirtz | MID | Liverpool | 7.8 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Tavernier | MID | Bournemouth | 6.9 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| O.Dango | MID | Brentford | 6.2 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Groß | MID | Brighton | 6.4 | [X]* | [X]* | [X]* | [X]* | . | 80% | PURE PUNT |
| Barnes | MID | Newcastle | 6.2 | [X]* | [X]* | [X]* | . | [X]* | 80% | FRINGE |
| Slater | MID | Hull City | 4.5 | . | . | . | [X]* | [X]* | 40% | HORIZON-DEPENDENT |
| Haaland | FWD | Man City | 15.7 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| McBurnie | FWD | Hull City | 5.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |

*Legend:* `[X]` = Unanimous Starter | `[X]*` = Starting Alteration | `[b]` = Bench | `.` = Unselected

*Diff-First Noise Suppression:* Filtered 3 static bench players (O'Nien, O'Shea, Walle Egeli).

## Strategic Asset Classification

- **The Immortals (8 Locks):** Ajer, De Cuyper, Haaland, Hill, McBurnie, O.Dango, Tavernier, Wirtz
- **The Horizon-Dependents (2 Assets):** Slater, Tzolakis
- **The Pure Punts (2 Assets):** Groß, Trafford
- **The Fringe / Volatile (1 Assets):** Barnes

## Weight Registry (Source of Truth)

```text
--- WEIGHT REGISTRY (SOURCE OF TRUTH) ---
EXP:0.00  -> [1.00, 0.00, 0.00, 0.00, 0.00]
EXP:0.25  -> [1.00, 0.25, 0.06, 0.02, 0.00]
EXP:0.50  -> [1.00, 0.50, 0.25, 0.12, 0.06]
EXP:0.75  -> [1.00, 0.75, 0.56, 0.42, 0.32]
EXP:1.00  -> [1.00, 1.00, 1.00, 1.00, 1.00]
```
