# Scenario Forge Analysis: GW3

**Total Scenarios Evaluated:** 3 (3 Successful)

## Temporal Stability Matrix

| Surname | Position | Team | Price | FLAT:1.00 | EXP:0.60 | EXP:0.20 | Robustness | Classification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Tzolakis | GKP | Hull City | 4.5 | [X] | [X] | [X] | 100% | IMMORTAL |
| Verbruggen | GKP | Brighton | 4.5 | [b] | . | . | 0% | UNSELECTED |
| Steele | GKP | Brighton | 4.0 | . | [b] | . | 0% | UNSELECTED |
| Forster | GKP | Bournemouth | 4.0 | . | . | [b] | 0% | UNSELECTED |
| Calafiori | DEF | Arsenal | 5.6 | [X] | [X] | [X] | 100% | IMMORTAL |
| Ajayi | DEF | Hull City | 4.1 | [X] | [X] | [X] | 100% | IMMORTAL |
| Tarkowski | DEF | Everton | 6.0 | [X]* | [X]* | . | 67% | HORIZON |
| Egan | DEF | Hull City | 4.0 | [b] | [X]* | [X]* | 67% | PUNT |
| Gabriel | DEF | Arsenal | 8.0 | [X]* | . | . | 33% | HORIZON |
| Thomas | DEF | Coventry City | 4.0 | . | [b] | [b] | 0% | UNSELECTED |
| Davis | DEF | Ipswich Town | 4.0 | . | . | [b] | 0% | UNSELECTED |
| B.Fernandes | MID | Man Utd | 12.0 | [X] | [X] | [X] | 100% | IMMORTAL |
| Saka | MID | Arsenal | 9.5 | [X] | [X] | [X] | 100% | IMMORTAL |
| Cherki | MID | Man City | 7.7 | [X] | [X] | [X] | 100% | IMMORTAL |
| Stach | MID | Leeds | 6.0 | . | [X]* | [X]* | 67% | PUNT |
| Palmer | MID | Chelsea | 9.6 | [X]* | . | . | 33% | HORIZON |
| Gibbs-White | MID | Nott'm Forest | 7.9 | [X]* | . | . | 33% | HORIZON |
| Gakpo | MID | Liverpool | 7.0 | . | . | [X]* | 33% | PUNT |
| Yalcouyé | MID | Brighton | 4.5 | . | [b] | . | 0% | UNSELECTED |
| João Pedro | FWD | Chelsea | 7.6 | [X] | [X] | [X] | 100% | IMMORTAL |
| Haaland | FWD | Man City | 15.5 | . | [X]* | [X]* | 67% | PUNT |
| Obi | FWD | Man Utd | 4.5 | [b] | . | . | 0% | UNSELECTED |

*Legend:* `[X]` = Unanimous Starter | `[X]*` = Starting Alteration | `[b]` = Bench | `.` = Unselected

*Diff-First Noise Suppression:* Filtered 1 static bench players (Walle Egeli).

## Strategic Asset Classification

- **The Immortals (7 Locks):** Ajayi, B.Fernandes, Calafiori, Cherki, João Pedro, Saka, Tzolakis
- **The Horizon-Dependents (4 Assets):** Gabriel, Gibbs-White, Palmer, Tarkowski
- **The Pure Punts (4 Assets):** Egan, Gakpo, Haaland, Stach
- **The Fringe / Volatile (0 Assets):** None

## Weight Registry (Source of Truth)

```text
--- WEIGHT REGISTRY (SOURCE OF TRUTH) ---
FLAT:1.00  -> [1.00, 1.00, 1.00, 1.00, 1.00]
EXP:0.60   -> [1.00, 0.60, 0.36, 0.22, 0.13]
EXP:0.20   -> [1.00, 0.20, 0.04, 0.01, 0.00]
```
