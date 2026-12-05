---
title: Season Retrospective
---

```sql retro_summary
select *
from fpl.retrospective
order by gw_from asc
```

```sql season_totals
select
    count(*) as transitions_evaluated,
    round(sum(prophecy_total_with_cap), 1) as total_prophecy_pts,
    round(sum(current_total_with_cap), 1) as total_current_pts,
    round(sum(alpha_pts), 1) as total_alpha_pts,
    round(avg(spearman_final_score), 3) as avg_spearman_final,
    round(avg(spearman_adjusted_form), 3) as avg_spearman_form,
    round(avg(prophecy_captain_pts * 2), 1) as avg_captain_doubled_pts
from fpl.retrospective
```

```sql cumulative_long
select gw_from, transition_label, 'Prophecy XI (2×C)' as Strategy, cum_prophecy_pts as Cumulative_Pts from fpl.retrospective
union all
select gw_from, transition_label, 'Current Squad XI (2×C)' as Strategy, cum_current_pts as Cumulative_Pts from fpl.retrospective
order by gw_from asc
```

```sql spearman_long
select gw_from, transition_label, 'Final_Score (Chimera)' as Signal, spearman_final_score as Spearman_Rho from fpl.retrospective
union all
select gw_from, transition_label, 'Adjusted_Form Only' as Signal, spearman_adjusted_form as Spearman_Rho from fpl.retrospective
order by gw_from asc
```

```sql transition_options
select gw_from, transition_label
from fpl.retrospective
order by gw_from desc
```

```sql transition_players
select
    surname as Player,
    team_tla as Club,
    position as Pos,
    price as Price,
    round(final_score, 2) as Predicted_Score,
    round(adjusted_form, 1) as Adj_Form,
    round(effective_fdr_5gw, 0) as FDR_5GW,
    actual_next_gw_pts as Realized_Pts,
    case
      when is_prophecy_captain then '★ CAPTAIN'
      when in_prophecy_xi then '★ Prophecy XI'
      when in_current_xi then '◆ Current XI'
      else ''
    end as Selection
from fpl.retrospective_players
where gw_from = coalesce(try_cast('${inputs.trans.value}' as integer), (select max(gw_from) from fpl.retrospective))
order by actual_next_gw_pts desc, final_score desc
```

# MULTI-GW WALK-FORWARD RETROSPECTIVE & SEASON ALPHA

Out-of-sample verification across every clean 1-GW transition (`next.Raw_TP - curr.Raw_TP`, automatically excluding early Bayesian-only vaults and duplicate zero-delta snapshots).

<Grid cols=5>
  <BigValue data={season_totals} value="total_prophecy_pts" title="Prophecy XI Realized" fmt="num1" />
  <BigValue data={season_totals} value="total_current_pts" title="Current XI Realized" fmt="num1" />
  <BigValue data={season_totals} value="total_alpha_pts" title="Cumulative Chimera Alpha" fmt={'+0.0" pts";-0.0" pts";0.0" pts"'} />
  <BigValue data={season_totals} value="avg_spearman_final" title="Avg Spearman ρ (Score)" fmt="0.000" />
  <BigValue data={season_totals} value="avg_captain_doubled_pts" title="Avg Captain (2×) Return" fmt="num1" />
</Grid>

---

## Cumulative Realized Points Trajectory & Weekly Alpha

<Grid cols=2>
  <div class="rounded-xl border border-base-300 bg-base-200 p-3 shadow-sm">
    <LineChart
      data={cumulative_long}
      x="transition_label"
      y="Cumulative_Pts"
      series="Strategy"
      sort={false}
      title="Cumulative Realized Points (Including 2× Captain)"
      subtitle="Walk-forward realized scoring across clean 1-GW transitions"
      markers={true}
      colorPalette={['#059669', '#0284C7']}
      renderer="svg"
    />
  </div>
  <div class="rounded-xl border border-base-300 bg-base-200 p-3 shadow-sm">
    <BarChart
      data={retro_summary}
      x="transition_label"
      y="alpha_pts"
      sort={false}
      title="Weekly Chimera Alpha (Prophecy XI − Current XI)"
      subtitle="Realized point swing per gameweek transition"
      yFmt="+0.0;-0.0;0.0"
      labels={true}
      colorPalette={['#D97706']}
      renderer="svg"
    />
  </div>
</Grid>

---

## Predictive Signal Strength: Chimera `Final_Score` vs. `Adjusted_Form` Alone

<div class="rounded-xl border border-base-300 bg-base-200 p-3 shadow-sm mb-4">
  <BarChart
    data={spearman_long}
    x="transition_label"
    y="Spearman_Rho"
    series="Signal"
    type="grouped"
    sort={false}
    title="Rank Correlation Against Next-GW Actual Points (Spearman ρ)"
    subtitle="Higher ρ = stronger predictive ranking across the active ~190-player market"
    yFmt="0.00"
    colorPalette={['#4F46E5', '#EA580C']}
    renderer="svg"
  />
</div>

## Gameweek-by-Gameweek Walk-Forward Audit & Captaincy Ledger

<DataTable data={retro_summary} rows=15>
  <Column id="transition_label" title="Transition" />
  <Column id="model_era" title="Era" />
  <Column id="prophecy_total_with_cap" title="Prophecy (2×C)" fmt="num1" />
  <Column id="prophecy_captain" title="Prophecy (C)" />
  <Column id="prophecy_captain_pts" title="(C) Pts" fmt="num1" />
  <Column id="current_total_with_cap" title="Current (2×C)" fmt="num1" />
  <Column id="alpha_pts" title="Alpha" fmt="+0.0;-0.0;0.0" />
  <Column id="cum_alpha_pts" title="Cum. Alpha" fmt="+0.0;-0.0;0.0" />
  <Column id="spearman_final_score" title="Spearman ρ" fmt="0.000" />
</DataTable>

---

## Transition Player Drill-Down (Predicted vs. Realized Haul)

<Dropdown data={transition_options} name="trans" value="gw_from" label="transition_label" order="gw_from desc" defaultValue="latest" title="Inspect Transition">
  <DropdownOption value="latest" valueLabel="Latest Transition" />
</Dropdown>

<DataTable data={transition_players} rows=20 search={true}>
  <Column id="Player" />
  <Column id="Club" />
  <Column id="Pos" />
  <Column id="Price" fmt={'"£"0.0"m"'} />
  <Column id="Predicted_Score" title="Predicted" fmt="num2" />
  <Column id="Adj_Form" title="Adj Form" fmt="num1" />
  <Column id="FDR_5GW" title="5-GW FDR" fmt="num0" />
  <Column id="Realized_Pts" title="Actual Pts" fmt="num1" />
  <Column id="Selection" />
</DataTable>
