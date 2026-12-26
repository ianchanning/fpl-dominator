# Scenario Forge Analysis: GW17

**Total Scenarios Evaluated:** 5 (5 Successful)

## Temporal Stability Matrix

| Surname | Position | Team | Price | EXP:0.00 | EXP:0.25 | EXP:0.50 | EXP:0.75 | EXP:1.00 | Robustness | Classification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Tzolakis | GKP | Hull City | 4.7 | . | . | [X]* | [X]* | [X]* | 60% | HORIZON |
| Verbruggen | GKP | Brighton | 5.0 | [X]* | [X]* | . | . | . | 40% | PUNT |
| Forster | GKP | Bournemouth | 3.9 | [b] | [b] | [b] | [b] | . | 0% | UNSELECTED |
| Woodman | GKP | Liverpool | 3.9 | . | . | . | . | [b] | 0% | UNSELECTED |
| De Cuyper | DEF | Brighton | 5.8 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Hall | DEF | Newcastle | 5.2 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Vuskovic | DEF | Brighton | 5.6 | . | . | [X]* | [X]* | [X]* | 60% | HORIZON |
| Jacquet | DEF | Liverpool | 5.3 | [X]* | . | . | . | . | 20% | PUNT |
| Hume | DEF | Sunderland | 4.1 | . | [X]* | . | . | . | 20% | FRINGE |
| B.Fernandes | MID | Man Utd | 11.7 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Palmer | MID | Chelsea | 9.5 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Tavernier | MID | Bournemouth | 6.8 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Groß | MID | Brighton | 6.4 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Kluivert | MID | Bournemouth | 5.9 | . | . | [X]* | [X]* | [X]* | 60% | HORIZON |
| Neto | MID | Chelsea | 6.6 | . | [X]* | . | . | . | 20% | FRINGE |
| Garner | MID | Everton | 6.0 | [X]* | . | . | . | . | 20% | PUNT |
| Haaland | FWD | Man City | 15.9 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |
| Calvert-Lewin | FWD | Leeds | 6.5 | [X] | [X] | [X] | [X] | [X] | 100% | IMMORTAL |

*Legend:* `[X]` = Unanimous Starter | `[X]*` = Starting Alteration | `[b]` = Bench | `.` = Unselected

*Diff-First Noise Suppression:* Filtered 3 static bench players (Egan, Kusi-Asare, O'Nien).

## Strategic Asset Classification

- **The Immortals (8 Locks):** B.Fernandes, Calvert-Lewin, De Cuyper, Groß, Haaland, Hall, Palmer, Tavernier
- **The Horizon-Dependents (3 Assets):** Kluivert, Tzolakis, Vuskovic
- **The Pure Punts (3 Assets):** Garner, Jacquet, Verbruggen
- **The Fringe / Volatile (2 Assets):** Hume, Neto

## Weight Registry (Source of Truth)

```text
--- WEIGHT REGISTRY (SOURCE OF TRUTH) ---
EXP:0.00  -> [1.00, 0.00, 0.00, 0.00, 0.00]
EXP:0.25  -> [1.00, 0.25, 0.06, 0.02, 0.00]
EXP:0.50  -> [1.00, 0.50, 0.25, 0.12, 0.06]
EXP:0.75  -> [1.00, 0.75, 0.56, 0.42, 0.32]
EXP:1.00  -> [1.00, 1.00, 1.00, 1.00, 1.00]
```
