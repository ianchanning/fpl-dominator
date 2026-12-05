---
title: Challengers & Regime Shift
---

```sql gw_options
select gw, gw_label
from fpl.gw_summary
order by gw desc
```

```sql pos_options
select 'GKP' as pos, 1 as ord
union all select 'DEF', 2
union all select 'MID', 3
union all select 'FWD', 4
```

```sql challengers
select *
from fpl.players
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and position = case when '${inputs.pos.value}' in ('', 'undefined', 'null', '%') then 'MID' else '${inputs.pos.value}' end
  and tp > 0
order by final_score desc
limit 18
```

```sql spotlight_options
select surname, surname || ' (' || team_tla || ', £' || cast(price as varchar) || 'm)' as label, final_score
from fpl.players
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and position = case when '${inputs.pos.value}' in ('', 'undefined', 'null', '%') then 'MID' else '${inputs.pos.value}' end
  and tp > 0
order by final_score desc
limit 18
```

```sql challenger_table
select
    pos_rank as V3_Rank,
    neutral_fdr_rank as Talent_Rank,
    fdr_rank_shift as Schedule_Shift,
    flat_horizon_rank as Flat_5GW_Rank,
    surname as Player,
    team_tla as Club,
    price as Price,
    round(final_score, 2) as Final_Score,
    round(score_per_million, 2) as Score_per_M,
    round(effective_fdr_5gw, 0) as Wtd_FDR,
    round(flat_5gw_fdr, 0) as Flat_FDR,
    round(fdr_swing_pts, 1) as FDR_Swing,
    squad_role as Role
from fpl.players
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and position = case when '${inputs.pos.value}' in ('', 'undefined', 'null', '%') then 'MID' else '${inputs.pos.value}' end
  and tp > 0
order by final_score desc
limit 18
```

# POSITIONAL CHALLENGERS & SCHEDULE REGIME SHIFT

Compare how positional rankings shift across three scoring lenses:
1. **Fixture-Neutral Talent** (pure `TP + Captaincy + SPP + Retro Form` ignoring fixtures)
2. **Flat 5-GW Horizon** (`[1, 1, 1, 1, 1]` equal fixture weights)
3. **Chimera V3 Front-Loaded** (asymmetric positional elasticity `1.90 / 1.10` + front-loaded weights)

Assets moving **right (`▲`)** are surging on soft imminent schedules; assets shifting **left (`▼`)** are fixture-suppressed elites whose raw talent outstrips their near-term run.

<div class="flex flex-wrap items-center gap-4 mb-4">
  <Dropdown data={gw_options} name="gw" value="gw" label="gw_label" order="gw desc" defaultValue="latest" title="Gameweek Vault">
    <DropdownOption value="latest" valueLabel="Latest GW" />
  </Dropdown>
  <ButtonGroup data={pos_options} name="pos" value="pos" label="pos" order="ord asc" defaultValue="MID" title="Position Focus" />
  <Dropdown data={spotlight_options} name="spotlight" value="surname" label="label" multiple={true} noDefault={true} title="Spotlight Players" />
</div>

<RegimeShiftChart
  data={challengers}
  highlight={inputs.spotlight?.value}
  title={`${inputs.pos?.value || 'MID'} Challengers — Fixture-Neutral vs. Flat 5-GW vs. Chimera V3`}
  height="540px"
/>

---

## Challenger Points Breakdown & Value Efficiency

<ScoreBreakdownChart
  data={challengers}
  title={`Top ${inputs.pos?.value || 'MID'} Challengers — Exact Score Anatomy & £m Efficiency`}
  subtitle="See whether a challenger's rank comes from durable Base TP, Set-Piece Potency, Schedule Tailwind, or Recent Form Surge"
  height="540px"
  limit={15}
/>

---

## Positional Regime Shift Ledger

<DataTable data={challenger_table} rows=18 search={true} emptySet="pass">
  <Column id="V3_Rank" title="V3 #" fmt="num0" />
  <Column id="Talent_Rank" title="Neutral #" fmt="num0" />
  <Column id="Schedule_Shift" title="Shift" fmt="+0;-0;0" />
  <Column id="Flat_5GW_Rank" title="Flat 5GW #" fmt="num0" />
  <Column id="Player" />
  <Column id="Club" />
  <Column id="Price" fmt={'"£"0.0"m"'} />
  <Column id="Final_Score" title="Final Score" fmt="num2" />
  <Column id="Score_per_M" title="Score/£m" fmt="num2" />
  <Column id="Wtd_FDR" title="Wtd FDR" fmt="num0" />
  <Column id="Flat_FDR" title="Flat FDR" fmt="num0" />
  <Column id="FDR_Swing" title="FDR Swing" fmt="+0.0;-0.0;0.0" />
  <Column id="Role" />
</DataTable>
