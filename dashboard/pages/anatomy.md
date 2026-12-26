---
title: Player Score Anatomy
---

```sql gw_options
select gw, gw_label
from fpl.gw_summary
order by gw desc
```

```sql meta
select * from fpl.config_meta
```

```sql cohort_options
select 'PROPHECY' as code, 'Prophecy XI (11)' as label, 1 as ord
union all select 'CURRENT', 'Current Squad (15)', 2
union all select 'ALL', 'Top 20 Overall', 3
union all select 'GKP', 'Top Goalkeepers', 4
union all select 'DEF', 'Top Defenders', 5
union all select 'MID', 'Top Midfielders', 6
union all select 'FWD', 'Top Forwards', 7
```

```sql player_picker
select distinct surname, surname || ' (' || team_tla || ', ' || position || ', £' || cast(price as varchar) || 'm)' as display_name, final_score
from fpl.players
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and tp > 0
order by final_score desc
```

```sql cohort_players
select *
from fpl.players
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and tp > 0
  and (
    (case when '${inputs.cohort.value}' in ('', 'undefined', 'null', '%') then 'PROPHECY' else '${inputs.cohort.value}' end = 'PROPHECY' and in_prophecy_xi = true)
    or (case when '${inputs.cohort.value}' in ('', 'undefined', 'null', '%') then 'PROPHECY' else '${inputs.cohort.value}' end = 'CURRENT' and in_current_squad = true)
    or (case when '${inputs.cohort.value}' in ('', 'undefined', 'null', '%') then 'PROPHECY' else '${inputs.cohort.value}' end = 'ALL')
    or (position = case when '${inputs.cohort.value}' in ('', 'undefined', 'null', '%') then 'PROPHECY' else '${inputs.cohort.value}' end)
  )
order by final_score desc
limit 20
```

```sql all_active_gw_players
select *
from fpl.players
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and tp > 0
order by final_score desc
```

```sql cohort_totals
with base as (
  select *
  from fpl.players
  where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
    and tp > 0
    and (
      (case when '${inputs.cohort.value}' in ('', 'undefined', 'null', '%') then 'PROPHECY' else '${inputs.cohort.value}' end = 'PROPHECY' and in_prophecy_xi = true)
      or (case when '${inputs.cohort.value}' in ('', 'undefined', 'null', '%') then 'PROPHECY' else '${inputs.cohort.value}' end = 'CURRENT' and in_current_squad = true)
      or (case when '${inputs.cohort.value}' in ('', 'undefined', 'null', '%') then 'PROPHECY' else '${inputs.cohort.value}' end = 'ALL')
      or (position = case when '${inputs.cohort.value}' in ('', 'undefined', 'null', '%') then 'PROPHECY' else '${inputs.cohort.value}' end)
    )
  order by final_score desc
  limit 20
)
select
    count(*) as players_shown,
    round(avg(final_score), 2) as avg_final_score,
    round(avg(base_tp_pts), 1) as avg_base_tp,
    round(avg(fdr_swing_pts), 1) as avg_fdr_swing,
    round(avg(spp_pts), 1) as avg_spp_pts,
    round(avg(form_pts), 1) as avg_form_pts
from base
```

```sql anatomy_ledger
select
    surname as Player,
    team_tla as Club,
    position as Pos,
    price as Price,
    round(base_tp_pts, 1) as Base_TP,
    round(captaincy_pts, 1) as Captaincy,
    round(fdr_multiplier, 3) as FDR_Mult,
    round(fdr_swing_pts, 2) as FDR_Swing,
    round(spp_pts, 2) as SPP_Pts,
    round(form_pts, 2) as Form_Pts,
    round(final_score, 2) as Final_Score,
    round(score_per_million, 2) as Score_per_M,
    round(effective_fdr_5gw, 0) as FDR_5GW,
    squad_role as Role
from fpl.players
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and tp > 0
order by final_score desc
```

# PLAYER SCORE ANATOMY // PREDICTED POINTS BREAKDOWN

Every Chimera V3 `Final_Score` is 100% transparent — zero black-box magic. Each player's projection decomposes bit-for-bit into five orthogonal forces governed by `config.yaml`:

<div class="rounded-xl border border-base-300 bg-base-200 p-4 mb-5 text-sm leading-relaxed">
  <strong>Exact Chimera V3 Sovereign Trinity Equation:</strong><br/>
  <code>Final_Score = [ Base_TP_rate + Captaincy_rate + Positional_FDR_Swing ] + [ clip(SPP, 0, {meta[0]?.spp_cap}) × {meta[0]?.spp_scale} × √fdr_mult ] + [ {meta[0]?.form_factor_weight} × signed_log1p(|Adjusted_Form| / {meta[0]?.form_saturation_scale}) ]</code><br/>
  <span class="text-base-content-muted text-xs">
    Where <code>fdr_mult = ({meta[0]?.fdr_parity} / 1000) × ({meta[0]?.fdr_parity} / Effective_FDR_5GW)^exp</code> —
    steeper <code>exp = {meta[0]?.fdr_def_exponent}</code> for GKP/DEF (clean-sheet volatility) vs <code>exp = {meta[0]?.fdr_att_exponent}</code> for MID/FWD (goal/assist resilience).
    Canonical FDR is <strong>Higher = Harder</strong>, so soft schedules (&lt; {meta[0]?.fdr_parity}) generate positive Emerald FDR tailwinds, while brutal runs (&gt; {meta[0]?.fdr_parity}) apply Crimson headwinds.
  </span>
</div>

<div class="flex flex-wrap items-center gap-4 mb-4">
  <Dropdown data={gw_options} name="gw" value="gw" label="gw_label" order="gw desc" defaultValue="latest" title="Gameweek Vault">
    <DropdownOption value="latest" valueLabel="Latest GW" />
  </Dropdown>
  <ButtonGroup data={cohort_options} name="cohort" value="code" label="label" order="ord asc" defaultValue="PROPHECY" title="Inspect Cohort" />
</div>

<Grid cols=5>
  <BigValue data={cohort_totals} value="avg_final_score" title="Cohort Avg Score" fmt="num2" />
  <BigValue data={cohort_totals} value="avg_base_tp" title="Avg Base TP" fmt="num1" />
  <BigValue data={cohort_totals} value="avg_fdr_swing" title="Avg FDR Swing" fmt="+0.0;-0.0;0.0" />
  <BigValue data={cohort_totals} value="avg_spp_pts" title="Avg Set Pieces" fmt="+0.0" />
  <BigValue data={cohort_totals} value="avg_form_pts" title="Avg Retro Form" fmt="+0.0" />
</Grid>

<ScoreBreakdownChart
  data={cohort_players}
  title="Stacked Score Decomposition (Hover Any Bar for Full Equation X-Ray)"
  subtitle="★ = Prophecy XI · ◆ = Current Squad · Green = Easy Fixture Boost · Red = Tough Fixture Penalty"
  height="580px"
  limit={20}
/>

---

## Head-to-Head Player X-Ray Comparator

Pick any players from the market pool to compare their exact predicted score components side by side:

<Dropdown
  data={player_picker}
  name="compare_players"
  value="surname"
  label="display_name"
  multiple={true}
  selectAllByDefault={false}
  noDefault={true}
  title="Compare Specific Players (Empty = Top 8)"
/>

<ScoreBreakdownChart
  data={all_active_gw_players}
  filterNames={inputs.compare_players?.value}
  title="Head-to-Head Component Comparison"
  subtitle="Isolate why one asset outranks another: season base, captaincy tier, schedule swing, set pieces, or recent fixture-adjusted form"
  height="400px"
  limit={8}
/>

---

## Complete Decomposition Ledger (All Active Scorers)

<DataTable data={anatomy_ledger} rows=25 search={true}>
  <Column id="Player" />
  <Column id="Club" />
  <Column id="Pos" />
  <Column id="Price" fmt={'"£"0.0"m"'} />
  <Column id="Base_TP" title="Base TP" fmt="num1" />
  <Column id="Captaincy" fmt="+0.0;-0.0;0.0" />
  <Column id="FDR_Mult" title="FDR ×" fmt="0.000" />
  <Column id="FDR_Swing" title="FDR Swing" fmt="+0.00;-0.00;0.00" />
  <Column id="SPP_Pts" title="SPP Pts" fmt="num2" />
  <Column id="Form_Pts" title="Form Pts" fmt="num2" />
  <Column id="Final_Score" title="Final Score" fmt="num2" />
  <Column id="Score_per_M" title="Score/£m" fmt="num2" />
  <Column id="FDR_5GW" title="5-GW FDR" fmt="num0" />
  <Column id="Role" />
</DataTable>
