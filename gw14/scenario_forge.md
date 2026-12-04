# Scenario Forge Analysis: GW14

**Total Scenarios Evaluated:** 5 (5 Successful)

## Temporal Stability Matrix

| Surname | Position | Team | Price | LIN:0.50 | LIN:0.40 | LIN:0.30 | LIN:0.20 | LIN:0.10 | Robustness | Classification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Verbruggen | GKP | Brighton | 4.8 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Bentley | GKP | Coventry City | 3.9 | [b] | [b] | [b] | . | . | 0% | UNSELECTED |
| Woodman | GKP | Liverpool | 3.9 | . | . | . | [b] | [b] | 0% | UNSELECTED |
| Gabriel | DEF | Arsenal | 8.1 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| De Cuyper | DEF | Brighton | 5.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Hill | DEF | Bournemouth | 5.8 | [X]* | [X]* | [X]* | . | . | 60% | PURE PUNT |
| Van Hecke | DEF | Spurs | 5.3 | . | . | . | [X]* | [X]* | 40% | HORIZON-DEPENDENT |
| Wirtz | MID | Liverpool | 7.8 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Tavernier | MID | Bournemouth | 6.9 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Groß | MID | Brighton | 6.4 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| O.Dango | MID | Brentford | 6.2 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Haaland | FWD | Man City | 15.7 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Evanilson | FWD | Bournemouth | 6.7 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| McBurnie | FWD | Hull City | 5.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |

*Legend:* `[X]` = Unanimous Starter | `[X]*` = Starting Alteration | `[b]` = Bench | `.` = Unselected

*Diff-First Noise Suppression:* Filtered 3 static bench players (O'Nien, O'Shea, Slater).

## Strategic Asset Classification

- **The Immortals (10 Locks):** De Cuyper, Evanilson, Gabriel, Groß, Haaland, McBurnie, O.Dango, Tavernier, Verbruggen, Wirtz
- **The Horizon-Dependents (1 Assets):** Van Hecke
- **The Pure Punts (1 Assets):** Hill
- **The Fringe / Volatile (0 Assets):** None

## Weight Registry (Source of Truth)

```text
--- WEIGHT REGISTRY (SOURCE OF TRUTH) ---
LIN:0.50  -> [1.00, 0.50, 0.00, 0.00, 0.00]
LIN:0.40  -> [1.00, 0.60, 0.20, 0.00, 0.00]
LIN:0.30  -> [1.00, 0.70, 0.40, 0.10, 0.00]
LIN:0.20  -> [1.00, 0.80, 0.60, 0.40, 0.20]
LIN:0.10  -> [1.00, 0.90, 0.80, 0.70, 0.60]
```
