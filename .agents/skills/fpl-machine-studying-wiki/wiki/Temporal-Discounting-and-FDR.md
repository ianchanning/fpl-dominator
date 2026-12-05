# Temporal Discounting & Weighted Fixture Difficulty (FDR)

## 1. The Sovereign Law
Calculate multi-gameweek fixture difficulty ratings using temporal decay weighting ($w = [1.0, 0.8, 0.6, 0.4, 0.2]$) rather than flat arithmetic means: near-term fixtures have exponentially higher impact on transfer expected value than distant fixtures.

---

## 2. The Formulation & Trigger Context
In early versions of BAMF Dominator, fixture horizon metrics used naive arithmetic means over 5 Gameweeks:
$$\text{Naive\_FDR} = \frac{1}{5} \sum_{t=1}^5 \text{FDR}_t$$

### The Flaw of Equal Importance
- **The Immediacy Trap:** A team facing Manchester City away (FDR 5) in GW30 followed by four easy fixtures (FDR 2, 2, 2, 2) has the exact same average FDR ($2.6$) as a team facing four easy fixtures first (FDR 2, 2, 2, 2) followed by Manchester City in GW34!
- **Transfer Horizon Reality:** In FPL, free transfers are accumulated weekly. Buying a player who blanks or gets benched in the immediate next Gameweek causes immediate rank drops and burns future transfers to fix. Immediate difficulty matters far more than difficulty 5 weeks out.

---

## 3. Dynamic Chaos vs. Typed Mathematical Truth

| Dimension | Flat Arithmetic Mean (`.mean()`) | Temporal Discounting Horizon |
| :--- | :--- | :--- |
| **Time Preference** | Timeless; treats Gameweek $t+5$ identically to Gameweek $t+1$. | **Present-Biased:** Near-term fixtures weighted up to $5\times$ higher than distant fixtures. |
| **Transfer Agility** | Encourages holding players through tough immediate fixtures. | Recommends tactical short-term punts and timely exits before fixture swings. |
| **Mathematical Formula** | $\bar{F} = \frac{1}{H} \sum_{t=1}^H F_t$ | $F_{\text{eff}} = \frac{\sum_{t=1}^H w_t F_t}{\sum_{t=1}^H w_t}$ with $w = [1.0, 0.8, 0.6, 0.4, 0.2]$. |

---

## 4. The Implementation Pattern (`grand_synthesis.py`)

```python
import numpy as np
import pandas as pd


def calculate_temporal_fdr(fixtures_df, weights=None):
    """
    Calculates weighted FDR for each team across upcoming horizon.
    Default weights: [1.0, 0.8, 0.6, 0.4, 0.2] for 5-GW horizon.
    """
    if weights is None:
        weights = [1.0, 0.8, 0.6, 0.4, 0.2]

    weights = np.array(weights[:5])
    weight_sum = weights.sum()

    team_fdr_scores = {}

    for team, group in fixtures_df.groupby("Team"):
        # Sort chronologically by gameweek
        sorted_fixtures = group.sort_values("GW").head(5)

        attack_fdr = sorted_fixtures["FDR_Attack"].values
        defense_fdr = sorted_fixtures["FDR_Defense"].values

        # Ensure correct array length alignment
        n = len(attack_fdr)
        if n == 0:
            continue

        current_weights = weights[:n]
        current_sum = current_weights.sum()

        weighted_attack = np.dot(attack_fdr, current_weights) / current_sum
        weighted_defense = np.dot(defense_fdr, current_weights) / current_sum

        team_fdr_scores[team] = {
            "FDR_A_Horizon_5GW": weighted_attack,
            "FDR_D_Horizon_5GW": weighted_defense,
        }

    return pd.DataFrame.from_dict(team_fdr_scores, orient="index")
```

---

## 5. Per-GW Gaussian Probit FDR Rank Normalization (2026-12-05 Upgrade)

Raw Fantasy Football Scout (FFS) FDR ratings (`1000–1400`, higher = harder) are **non-normal, skewed, and positionally offset**: across 1,400 fixtures (`gw1`–`gw14`), `mean(FDR_A) = 1161.8` (`std = 69.9`, `skew = +0.82`) vs `mean(FDR_D) = 1195.7` (`std = 79.6`, `skew = +0.21`), with 249 neutral rows clumped at `1201`. Feeding raw values directly into `compute_positional_fdr_multiplier` systematically inflates attackers (`+2.4%`) over defenders (`-0.5%`) and produces lopsided Red Zone rates (`7.5%` ATT vs `21.4%` DEF).

### Canonical Formula (`grand_synthesis.py`: `apply_fixture_fdr_ranking`)
Prior to temporal weighting (`[1.0, 0.35, 0.15, 0.05, 0.02]`), active-horizon fixtures are ranked **independently within each `GW_Num` column** across teams for `FDR_A` and `FDR_D` via empirical mid-rank normal scores (pure stdlib `statistics.NormalDist().inv_cdf`):

$$u_{i,t} = \frac{\text{rank}_{\text{avg}}(F_{i,t}) - 0.5}{n_t}, \qquad \tilde{F}_{i,t} = 1200 + 90 \cdot \Phi^{-1}(u_{i,t})$$

- **Zero positional bias & exact symmetry:** Both `FDR_A` and `FDR_D` center at `1200.0` per GW, restoring symmetric Red Zone parity (`> 1250`).
- **Per-GW column independence:** Prevents lopsided GW+4/GW+5 slates from warping GW+1 (`63.7%` temporal weight).
- **Single shared chokepoint:** Configured in `config.yaml` (`temporal_discounting.fdr_ranking_mode: "gaussian_per_gw"`, `fdr_rank_center: 1200.0`, `fdr_rank_scale: 90.0`); propagates automatically to `bamf finalize`, `bamf forge`, `bamf wildcard`, `scripts/judge_walkforward.py`, and `bamf dashboard` (preserving `Raw_Effective_FDR_Horizon_5GW` for full auditability).
- **Out-of-sample verification (`scripts/judge_walkforward.py`, 17 clean transitions):** Lifts walk-forward score from **`930.0`** (`curr 479.0`, `arch 451.0`) to **`956.0 (+26.0)`** (`curr 498.0`, `arch 458.0`), **undefeated `6W–0L–11T`** across a broad $\sigma \in [70, 95]$ plateau.
