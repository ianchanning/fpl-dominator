---
title: Command & Prophecy
---

```sql gw_options
select gw, gw_label, model_era
from fpl.gw_summary
order by gw desc
```

```sql meta
select * from fpl.config_meta
```

```sql active_gw
select *
from fpl.gw_summary
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
```

```sql matchup
select *
from fpl.xi_matchup
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
order by slot_order asc
```

```sql upgrades
select
    cur_surname || ' → ' || opt_surname as swap_label,
    slot,
    score_delta,
    cost_delta,
    coalesce(nullif(forge_classification, ''), 'N/A') as forge_class,
    forge_robustness_pct
from fpl.xi_matchup
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and is_lock = false
order by score_delta desc
```

```sql prophecy_xi_anatomy
select *
from fpl.players
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and in_prophecy_xi = true
order by final_score desc
```

```sql squad_audit_rows
select
    surname as Player,
    team_tla as Club,
    position as Pos,
    case when is_starter then 'XI' else 'Bench' end as Role,
    cp as Price,
    sp as Sell_Price,
    round(final_score, 2) as Final_Score,
    round(effective_fdr_5gw, 0) as FDR_5GW,
    club_count as Club_Cap,
    alert_flag as Alert,
    case when in_prophecy_xi then 'Yes' else 'No' end as In_Prophecy
from fpl.squad_audit
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
order by is_starter desc, pos_order asc, final_score desc
```

```sql wildcard_paths
with g as (
  select * from fpl.gw_summary
  where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
)
select 'Path A — Status Quo (0 Hits)' as Strategy, wc_path_a as Projected_5GW_Pts, 'Free transfers only' as Notes from g
union all
select 'Path B — Manual Migration (-12 cap)' as Strategy, wc_path_b as Projected_5GW_Pts, cast(transfers_needed as integer) || ' transfers from optimum' as Notes from g
union all
select 'Path C — Wildcard Reset (Optimum)' as Strategy, wc_path_c as Projected_5GW_Pts, case when wc_should_trigger then 'FIRE WILDCARD' else 'HOLD WILDCARD' end as Notes from g
```

# BAMF DOMINATOR // WEEKLY COMMAND & PROPHECY

<div class="flex flex-wrap items-center gap-4 mb-4">
  <Dropdown data={gw_options} name="gw" value="gw" label="gw_label" order="gw desc" defaultValue="latest" title="Gameweek Vault">
    <DropdownOption value="latest" valueLabel="Latest GW" />
  </Dropdown>
</div>

{#if active_gw.length > 0}
<p class="text-sm text-base-content-muted mb-4">
  Active Vault: <strong>{active_gw[0].gw_label}</strong> ({active_gw[0].model_era}) ·
  Formations: Current <strong>{active_gw[0].current_formation}</strong> vs Prophecy <strong>{active_gw[0].prophecy_formation}</strong> ·
  Captain: <strong>{active_gw[0].captain}</strong> (VC: {active_gw[0].vice_captain}) ·
  Hyperparameters: Parity <code>{meta[0]?.fdr_parity}</code>, DEF exp <code>{meta[0]?.fdr_def_exponent}</code>, ATT exp <code>{meta[0]?.fdr_att_exponent}</code>, Form weight <code>{meta[0]?.form_factor_weight}</code>
</p>
{/if}

<Grid cols=5>
  <BigValue
    data={active_gw}
    value="current_xi_score"
    title="Current Best XI"
    fmt="num2"
  />
  <BigValue
    data={active_gw}
    value="prophecy_xi_score"
    title="Prophecy XI Score"
    fmt="num2"
    comparison="score_gain_pct"
    comparisonFmt={'+0.00"%";-0.00"%";0.00"%"'}
    comparisonTitle="vs Current XI"
  />
  <BigValue
    data={active_gw}
    value="prophecy_squad_cost"
    title="Optimal Squad Cost"
    fmt={'"£"#,##0.0"m"'}
    comparison="prophecy_itb"
    comparisonFmt={'"£"#,##0.0"m"'}
    comparisonTitle="In the Bank"
    comparisonDelta={false}
  />
  <BigValue
    data={active_gw}
    value="core_locks_count"
    title="Core Locks (/11)"
    fmt="num0"
    comparison="transfers_needed"
    comparisonFmt="0"
    comparisonTitle="15-Man Transfers"
    comparisonDelta={false}
  />
  <BigValue
    data={active_gw}
    value="wc_advantage"
    title="Wildcard Net Advantage"
    fmt={'+0.0" pts";-0.0" pts";0.0" pts"'}
    comparison="wc_threshold"
    comparisonFmt={'0.0" pts"'}
    comparisonTitle="Option Threshold"
    comparisonDelta={false}
  />
</Grid>

---

## Starting XI Matchup: Current Best Valid XI vs. Chimera Prophecy

<XiMatchupChart data={matchup} height="500px" />

## Prioritized Upgrade Paths & Wildcard Option Audit

<Grid cols=2>
  <div class="rounded-xl border border-base-300 bg-base-200 p-3 shadow-sm">
    <BarChart
      data={upgrades}
      x="swap_label"
      y="score_delta"
      swapXY={true}
      sort={false}
      title="Prioritized Upgrade Paths (Starting XI Score Gain)"
      subtitle="Ranked by immediate Chimera Final_Score delta per transfer"
      yFmt="+0.00"
      labels={true}
      colorPalette={['#059669']}
      emptySet="pass"
      emptyMessage="All 11 starters match Prophecy XI!"
      renderer="svg"
    />
  </div>
  <div class="rounded-xl border border-base-300 bg-base-200 p-3 shadow-sm">
    <h3 class="text-sm font-bold text-primary uppercase tracking-wider mb-2">Upgrade ROI & Forge Stability</h3>
    <DataTable data={upgrades} rows=6 emptySet="pass" emptyMessage="All 11 starters locked!" search={false} downloadable={false}>
      <Column id="slot" title="Slot" />
      <Column id="swap_label" title="Upgrade Path" />
      <Column id="score_delta" title="Score Δ" fmt="+0.00" />
      <Column id="cost_delta" title="Cost Δ" fmt={'+"£"0.0"m";-"£"0.0"m";"£"0.0"m"'} />
      <Column id="forge_class" title="Forge Class" />
    </DataTable>
  </div>
</Grid>

---

## Why Chimera Picked This Starting XI — Exact Points Decomposition

<ScoreBreakdownChart
  data={prophecy_xi_anatomy}
  title="Prophecy Starting XI — Exact Chimera V3 Score Breakdown"
  subtitle="Every starter decomposed into Base TP + Captaincy + Positional FDR Swing + SPP·√FDR + 0.80×Adjusted_Form"
  height="460px"
  limit={11}
/>

---

## Squad Audit, Bench Alerts & RFC-004 Wildcard 3-Path Gauntlet

{#if active_gw.length > 0}
<Grid cols=2>
  <div class="rounded-xl border border-base-300 bg-base-200 p-4">
    <h3 class="text-sm font-bold text-warning uppercase tracking-wider mb-2">Bench & Club-Cap Audit</h3>
    <p class="text-sm mb-1"><strong>Bench Alerts:</strong> {active_gw[0].bench_alerts}</p>
    <p class="text-sm mb-1"><strong>Club 3/3 Cap:</strong> {active_gw[0].club_cap_alerts}</p>
    <p class="text-sm"><strong>Red-Zone Starters (&gt;1250 FDR):</strong> {active_gw[0].red_zone_starters} / {meta[0]?.red_zone_limit} allowed</p>
  </div>
  <div class="rounded-xl border border-base-300 bg-base-200 p-4">
    <h3 class="text-sm font-bold text-primary uppercase tracking-wider mb-2">RFC-004 Wildcard Option Evaluation</h3>
    <DataTable data={wildcard_paths} rows=3 search={false} downloadable={false}>
      <Column id="Strategy" />
      <Column id="Projected_5GW_Pts" title="5-GW Proj Pts" fmt="num1" />
      <Column id="Notes" />
    </DataTable>
  </div>
</Grid>
{/if}

### Current 15-Man Squad Status Ledger

<DataTable data={squad_audit_rows} rows=15 search={true}>
  <Column id="Player" />
  <Column id="Club" />
  <Column id="Pos" />
  <Column id="Role" />
  <Column id="Price" fmt={'"£"0.0"m"'} />
  <Column id="Final_Score" title="Final Score" fmt="num2" />
  <Column id="FDR_5GW" title="5-GW FDR" fmt="num0" />
  <Column id="Club_Cap" title="Club /3" fmt="num0" />
  <Column id="Alert" />
  <Column id="In_Prophecy" title="Prophecy XI" />
</DataTable>
