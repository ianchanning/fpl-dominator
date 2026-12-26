# Scenario Forge Analysis: GW17

**Total Scenarios Evaluated:** 5 (5 Successful)

## Temporal Stability Matrix

| Surname | Position | Team | Price | EXP:0.00 | EXP:0.25 | EXP:0.50 | EXP:0.75 | EXP:1.00 | Robustness | Classification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Tzolakis | GKP | Hull City | 4.7 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| De Cuyper | DEF | Brighton | 5.8 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Vuskovic | DEF | Brighton | 5.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Muharemović | DEF | Leeds | 5.5 | . | [X]* | [X]* | [X]* | [X]* | 80% | HORIZON |
| Jacquet | DEF | Liverpool | 5.3 | [X]* | . | . | . | . | 20% | PUNT |
| B.Fernandes | MID | Man Utd | 11.7 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Neto | MID | Chelsea | 6.6 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Groß | MID | Brighton | 6.4 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Tavernier | MID | Bournemouth | 6.8 | . | [X]* | [X]* | [X]* | [X]* | 80% | HORIZON |
| Ødegaard | MID | Arsenal | 6.8 | . | [X]* | [X]* | [X]* | [X]* | 80% | HORIZON |
| Palmer | MID | Chelsea | 9.5 | [X]* | . | . | . | . | 20% | PUNT |
| Slater | MID | Hull City | 4.5 | [b] | . | . | . | . | 0% | UNSELECTED |
| Haaland | FWD | Man City | 15.9 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Calvert-Lewin | FWD | Leeds | 6.5 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Barry | FWD | Everton | 5.7 | [X]* | . | . | . | . | 20% | PUNT |
| Kusi-Asare | FWD | Fulham | 4.2 | . | [b] | [b] | [b] | [b] | 0% | UNSELECTED |

*Legend:* `[X]` = Unanimous Starter | `[X]*` = Starting Alteration | `[b]` = Bench | `.` = Unselected

*Diff-First Noise Suppression:* Filtered 3 static bench players (Egan, Forster, O'Nien).

## Strategic Asset Classification

- **The Immortals (8 Locks):** B.Fernandes, Calvert-Lewin, De Cuyper, Groß, Haaland, Neto, Tzolakis, Vuskovic
- **The Horizon-Dependents (3 Assets):** Muharemović, Tavernier, Ødegaard
- **The Pure Punts (3 Assets):** Barry, Jacquet, Palmer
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
