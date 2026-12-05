---
title: Value Pareto Frontier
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

```sql active_pool
select *
from fpl.players
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and tp > 0
order by final_score desc
```

```sql zoomed_pool
select *
from fpl.players
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and position = case when '${inputs.focus_pos.value}' in ('', 'undefined', 'null', '%') then 'MID' else '${inputs.focus_pos.value}' end
  and tp > 0
order by final_score desc
```

```sql pareto_gems
select
    position as Pos,
    pareto_order as Step,
    surname as Player,
    team_tla as Club,
    price as Price,
    round(final_score, 2) as Final_Score,
    round(score_per_million, 2) as Score_per_M,
    round(base_tp_pts, 0) as Base_TP,
    round(fdr_swing_pts, 1) as FDR_Swing,
    round(spp_pts, 1) as SPP_Pts,
    round(form_pts, 1) as Form_Pts,
    round(effective_fdr_5gw, 0) as FDR_5GW,
    squad_role as Squad_Role
from fpl.players
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and is_pareto_frontier = true
order by pos_order asc, pareto_order asc
```

```sql full_pool_table
select
    surname as Player,
    team_tla as Club,
    position as Pos,
    price as Price,
    round(final_score, 2) as Final_Score,
    round(score_per_million, 2) as Score_per_M,
    round(pareto_gap, 2) as Pareto_Gap,
    case when is_pareto_frontier then '⚡ Frontier' else '' end as Frontier,
    round(adjusted_form, 1) as Adj_Form,
    round(spp, 1) as SPP,
    round(effective_fdr_5gw, 0) as FDR_5GW,
    squad_role as Role
from fpl.players
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and tp > 0
order by final_score desc
```

# PLAYER VALUE & PARETO FRONTIER LANDSCAPE

Hover any point to inspect the player's **exact Chimera V3 score breakdown**, **Pareto frontier efficiency gap**, and **5-GW Effective FDR**.
**★ Gold Stars** = Prophecy XI Starters · **◆ Cyan Diamonds** = Current Squad Only · **Dashed Curve** = Non-Dominated Value Pareto Frontier · **Color** = Adjusted Form · **Size** ∝ Set-Piece Potency (SPP).

<div class="flex flex-wrap items-center gap-4 mb-4">
  <Dropdown data={gw_options} name="gw" value="gw" label="gw_label" order="gw desc" defaultValue="latest" title="Gameweek Vault">
    <DropdownOption value="latest" valueLabel="Latest GW" />
  </Dropdown>
</div>

## 4-Position Value Frontier Matrix (GKP · DEF · MID · FWD)

<Grid cols=2>
  <ParetoFrontierChart data={active_pool} position="GKP" title="GKP — Goalkeepers" height="390px" compact={true} />
  <ParetoFrontierChart data={active_pool} position="DEF" title="DEF — Defenders" height="390px" compact={true} />
  <ParetoFrontierChart data={active_pool} position="MID" title="MID — Midfielders" height="390px" compact={true} />
  <ParetoFrontierChart data={active_pool} position="FWD" title="FWD — Forwards" height="390px" compact={true} />
</Grid>

---

## Single-Position Deep Zoom (Full Legend & Form Colorbar)

<ButtonGroup data={pos_options} name="focus_pos" value="pos" label="pos" order="ord asc" defaultValue="MID" title="Zoom Position" />

<ParetoFrontierChart
  data={zoomed_pool}
  position={inputs.focus_pos?.value || 'MID'}
  title={`${inputs.focus_pos?.value || 'MID'} Deep-Dive Value Frontier`}
  subtitle="Every dot carries a full Chimera V3 decomposition tooltip — hover to compare against the dashed frontier"
  height="520px"
  compact={false}
/>

---

## Mathematically Non-Dominated Value Frontier Anchors

Players sitting strictly on the `(Price ASC, Final_Score DESC)` Pareto skyline — no cheaper or equal-priced player outscores them.

<DataTable data={pareto_gems} rows=25 search={true}>
  <Column id="Pos" />
  <Column id="Player" />
  <Column id="Club" />
  <Column id="Price" fmt={'"£"0.0"m"'} />
  <Column id="Final_Score" title="Final Score" fmt="num2" />
  <Column id="Score_per_M" title="Score/£m" fmt="num2" />
  <Column id="Base_TP" title="Base TP" fmt="num0" />
  <Column id="FDR_Swing" title="FDR Swing" fmt="+0.0;-0.0;0.0" />
  <Column id="SPP_Pts" title="SPP Pts" fmt="num1" />
  <Column id="Form_Pts" title="Form Pts" fmt="num1" />
  <Column id="FDR_5GW" title="5-GW FDR" fmt="num0" />
  <Column id="Squad_Role" title="Role" />
</DataTable>

---

## Full Active Market Pool (Searchable DuckDB Table)

<DataTable data={full_pool_table} rows=20 search={true}>
  <Column id="Player" />
  <Column id="Club" />
  <Column id="Pos" />
  <Column id="Price" fmt={'"£"0.0"m"'} />
  <Column id="Final_Score" title="Final Score" fmt="num2" />
  <Column id="Score_per_M" title="Score/£m" fmt="num2" />
  <Column id="Pareto_Gap" title="Gap to Frontier" fmt="num2" />
  <Column id="Frontier" />
  <Column id="Adj_Form" title="Adj Form" fmt="num1" />
  <Column id="SPP" fmt="num1" />
  <Column id="FDR_5GW" title="5-GW FDR" fmt="num0" />
  <Column id="Role" />
</DataTable>
