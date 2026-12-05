# Scenario Forge Analysis: GW14

**Total Scenarios Evaluated:** 3 (3 Successful)

## Temporal Stability Matrix

| Surname | Position | Team | Price | EXP:0.00 | EXP:0.50 | EXP:1.00 | Robustness | Classification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Verbruggen | GKP | Brighton | 4.8 | . | . | [X]* | 33% | HORIZON-DEPENDENT |
| Tzolakis | GKP | Hull City | 4.7 | [b] | [X]* | . | 33% | FRINGE |
| Kinsky | GKP | Spurs | 4.5 | [X]* | [b] | [b] | 33% | PURE PUNT |
| Hill | DEF | Bournemouth | 5.8 | [X] | [X] | [X] | 100% | IMMORTAL |
| De Cuyper | DEF | Brighton | 5.6 | [X] | [X] | [X] | 100% | IMMORTAL |
| Van Hecke | DEF | Spurs | 5.3 | [X] | [X] | [X] | 100% | IMMORTAL |
| Davis | DEF | Ipswich Town | 4.0 | [b] | [b] | . | 0% | UNSELECTED |
| O'Shea | DEF | Ipswich Town | 3.9 | . | . | [b] | 0% | UNSELECTED |
| Wirtz | MID | Liverpool | 7.8 | [X] | [X] | [X] | 100% | IMMORTAL |
| Tavernier | MID | Bournemouth | 6.9 | [X] | [X] | [X] | 100% | IMMORTAL |
| Barnes | MID | Newcastle | 6.2 | [X] | [X] | [X] | 100% | IMMORTAL |
| O.Dango | MID | Brentford | 6.2 | [X] | [X] | [X] | 100% | IMMORTAL |
| Groß | MID | Brighton | 6.4 | . | . | [X]* | 33% | HORIZON-DEPENDENT |
| Rudoni | MID | Coventry City | 5.0 | [X]* | . | . | 33% | PURE PUNT |
| Slater | MID | Hull City | 4.5 | . | [b] | . | 0% | UNSELECTED |
| Haaland | FWD | Man City | 15.7 | [X] | [X] | [X] | 100% | IMMORTAL |
| McBurnie | FWD | Hull City | 5.6 | [X] | [X] | [X] | 100% | IMMORTAL |
| Evanilson | FWD | Bournemouth | 6.7 | . | [X]* | . | 33% | FRINGE |
| Thomas-Asante | FWD | Coventry City | 5.0 | [b] | . | . | 0% | UNSELECTED |
| Walle Egeli | FWD | Ipswich Town | 4.3 | . | . | [b] | 0% | UNSELECTED |

*Legend:* `[X]` = Unanimous Starter | `[X]*` = Starting Alteration | `[b]` = Bench | `.` = Unselected

*Diff-First Noise Suppression:* Filtered 1 static bench players (O'Nien).

## Strategic Asset Classification

- **The Immortals (9 Locks):** Barnes, De Cuyper, Haaland, Hill, McBurnie, O.Dango, Tavernier, Van Hecke, Wirtz
- **The Horizon-Dependents (2 Assets):** Groß, Verbruggen
- **The Pure Punts (2 Assets):** Kinsky, Rudoni
- **The Fringe / Volatile (2 Assets):** Evanilson, Tzolakis

## Weight Registry (Source of Truth)

```text
--- WEIGHT REGISTRY (SOURCE OF TRUTH) ---
EXP:0.00  -> [1.00, 0.00, 0.00, 0.00, 0.00]
EXP:0.50  -> [1.00, 0.50, 0.25, 0.12, 0.06]
EXP:1.00  -> [1.00, 1.00, 1.00, 1.00, 1.00]
```
