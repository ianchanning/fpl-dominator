# Scenario Forge Analysis: GW14

**Total Scenarios Evaluated:** 5 (5 Successful)

## Temporal Stability Matrix

| Surname | Position | Team | Price | EXP:0.00 | EXP:0.25 | EXP:0.50 | EXP:0.75 | EXP:1.00 | Robustness | Classification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Verbruggen | GKP | Brighton | 4.8 | . | [X]* | [X]* | [X]* | [X]* | 80% | HORIZON-DEPENDENT |
| Trafford | GKP | Leeds | 5.1 | [X]* | . | . | . | . | 20% | PURE PUNT |
| Bentley | GKP | Coventry City | 3.9 | [b] | [b] | . | . | . | 0% | UNSELECTED |
| Woodman | GKP | Liverpool | 3.9 | . | . | [b] | [b] | [b] | 0% | UNSELECTED |
| Gabriel | DEF | Arsenal | 8.1 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| De Cuyper | DEF | Brighton | 5.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Hill | DEF | Bournemouth | 5.8 | [X]* | [X]* | [X]* | . | [X]* | 80% | FRINGE |
| Van Hecke | DEF | Spurs | 5.3 | . | . | . | [X]* | [X]* | 40% | HORIZON-DEPENDENT |
| Muharemović | DEF | Leeds | 5.3 | [X]* | . | . | . | . | 20% | PURE PUNT |
| O'Shea | DEF | Ipswich Town | 3.9 | . | [b] | [b] | [b] | . | 0% | UNSELECTED |
| Tavernier | MID | Bournemouth | 6.9 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| O.Dango | MID | Brentford | 6.2 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Wirtz | MID | Liverpool | 7.8 | . | [X]* | [X]* | [X]* | [X]* | 80% | HORIZON-DEPENDENT |
| Groß | MID | Brighton | 6.4 | [X]* | [X]* | [X]* | [X]* | . | 80% | PURE PUNT |
| Alysson | MID | Aston Villa | 4.9 | [b] | . | . | . | . | 0% | UNSELECTED |
| Schlager | MID | Nott'm Forest | 4.9 | . | . | . | . | [b] | 0% | UNSELECTED |
| Haaland | FWD | Man City | 15.7 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Evanilson | FWD | Bournemouth | 6.7 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| McBurnie | FWD | Hull City | 5.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |

*Legend:* `[X]` = Unanimous Starter | `[X]*` = Starting Alteration | `[b]` = Bench | `.` = Unselected

*Diff-First Noise Suppression:* Filtered 2 static bench players (O'Nien, Slater).

## Strategic Asset Classification

- **The Immortals (7 Locks):** De Cuyper, Evanilson, Gabriel, Haaland, McBurnie, O.Dango, Tavernier
- **The Horizon-Dependents (3 Assets):** Van Hecke, Verbruggen, Wirtz
- **The Pure Punts (3 Assets):** Groß, Muharemović, Trafford
- **The Fringe / Volatile (1 Assets):** Hill

## Weight Registry (Source of Truth)

```text
--- WEIGHT REGISTRY (SOURCE OF TRUTH) ---
EXP:0.00  -> [1.00, 0.00, 0.00, 0.00, 0.00]
EXP:0.25  -> [1.00, 0.25, 0.06, 0.02, 0.00]
EXP:0.50  -> [1.00, 0.50, 0.25, 0.12, 0.06]
EXP:0.75  -> [1.00, 0.75, 0.56, 0.42, 0.32]
EXP:1.00  -> [1.00, 1.00, 1.00, 1.00, 1.00]
```
