---
title: Scenario Forge & Form Frauds
---

```sql forge_gw_options
select distinct gw, gw_label
from fpl.scenario_forge
order by gw desc
```

```sql all_gw_options
select gw, gw_label
from fpl.gw_summary
order by gw desc
```

```sql forge_cells
select *
from fpl.scenario_forge
where gw = coalesce(try_cast('${inputs.forge_gw.value}' as integer), (select max(gw) from fpl.scenario_forge))
order by class_order asc, robustness_pct desc, price desc, scenario_order asc
```

```sql forge_counts
select
    count(distinct case when classification = 'IMMORTAL' then surname end) as immortals,
    count(distinct case when classification = 'HORIZON' then surname end) as horizon_deps,
    count(distinct case when classification = 'PUNT' then surname end) as pure_punts,
    count(distinct case when classification = 'FRINGE' then surname end) as fringe,
    count(distinct scenario_name) as scenarios_run
from fpl.scenario_forge
where gw = coalesce(try_cast('${inputs.forge_gw.value}' as integer), (select max(gw) from fpl.scenario_forge))
```

```sql form_audit_scatter
select
    surname,
    team_tla,
    position,
    price,
    raw_form,
    adjusted_form,
    form_fraud_delta,
    form_ratio,
    form_efficiency,
    form_archetype,
    final_score
from fpl.form_frauds
where gw = coalesce(try_cast('${inputs.form_gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and raw_form > 0
order by form_fraud_delta desc
```

```sql form_table
select
    surname as Player,
    team_tla as Club,
    position as Pos,
    price as Price,
    raw_form as Raw_Form,
    adjusted_form as Adj_Form,
    form_fraud_delta as Lens_Delta,
    form_ratio as Difficulty_Mult,
    form_efficiency as Efficiency,
    form_archetype as Archetype,
    round(final_score, 2) as Final_Score,
    case when in_prophecy_xi then '★ XI' when in_current_squad then '◆ Owned' else '' end as Status
from fpl.form_frauds
where gw = coalesce(try_cast('${inputs.form_gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and raw_form > 0
order by form_fraud_delta desc
```

# SCENARIO FORGE & RETROSPECTIVE FORM AUDIT

Stress-test MILP squad stability across temporal decay horizons (`bamf forge`, RFC-008 / RFC-009) and expose stat-padding **Form Frauds** vs. fixture-hardened **Sleepers** (RFC-011).

## 1. Temporal Horizon Stability Matrix (`EXP:0.00` Myopic → `EXP:1.00` Flat 5-GW)

<div class="flex flex-wrap items-center gap-4 mb-4">
  <Dropdown data={forge_gw_options} name="forge_gw" value="gw" label="gw_label" order="gw desc" defaultValue="latest" title="Forge Report Vault">
    <DropdownOption value="latest" valueLabel="Latest Forge GW" />
  </Dropdown>
</div>

<Grid cols=5>
  <BigValue data={forge_counts} value="scenarios_run" title="Scenarios Solved" fmt="num0" />
  <BigValue data={forge_counts} value="immortals" title="Immortals (100%)" fmt="num0" />
  <BigValue data={forge_counts} value="horizon_deps" title="Horizon-Dependent" fmt="num0" />
  <BigValue data={forge_counts} value="pure_punts" title="Pure Punts" fmt="num0" />
  <BigValue data={forge_counts} value="fringe" title="Fringe / Volatile" fmt="num0" />
</Grid>

<ScenarioForgeMatrix data={forge_cells} height="560px" />

---

## 2. RFC-011 Retrospective Lens: Form Frauds vs. Fixture-Hardened Sleepers

The Retrospective Lens weights historical points by actual opposition difficulty (`Adjusted_Form = Σ (ΔPts_g × FDR_g / 1000)`). Players above the diagonal earned their points against brutal defenses (**Sleepers**); players hugging the floor padded stats against weak opposition (**Stat-Padding Risk**).

<div class="flex flex-wrap items-center gap-4 mb-4">
  <Dropdown data={all_gw_options} name="form_gw" value="gw" label="gw_label" order="gw desc" defaultValue="latest" title="Form Audit Gameweek">
    <DropdownOption value="latest" valueLabel="Latest GW" />
  </Dropdown>
</div>

<div class="rounded-xl border border-base-300 bg-base-200 p-3 shadow-sm mb-4">
  <ScatterPlot
    data={form_audit_scatter}
    x="raw_form"
    y="adjusted_form"
    series="form_archetype"
    tooltipTitle="surname"
    xAxisTitle="Raw Form (Unweighted Points)"
    yAxisTitle="Adjusted Form (Difficulty-Weighted)"
    title="Raw Form vs. Retrospective Adjusted Form"
    subtitle="Higher lift above Raw Form = tougher past opponents conquered"
    pointSize={10}
    colorPalette={['#059669', '#0284C7', '#DC2626']}
    emptySet="pass"
    emptyMessage="Retrospective form requires GW4+ vaults with Raw_Form data."
    renderer="svg"
  />
</div>

<DataTable data={form_table} rows=20 search={true} emptySet="pass" emptyMessage="No form data for this gameweek">
  <Column id="Player" />
  <Column id="Club" />
  <Column id="Pos" />
  <Column id="Price" fmt={'"£"0.0"m"'} />
  <Column id="Raw_Form" title="Raw Form" fmt="num1" />
  <Column id="Adj_Form" title="Adj Form" fmt="num2" />
  <Column id="Lens_Delta" title="Lens Lift" fmt="+0.00;-0.00;0.00" />
  <Column id="Difficulty_Mult" title="Past FDR ×" fmt="0.000" />
  <Column id="Efficiency" fmt="num2" />
  <Column id="Archetype" />
  <Column id="Final_Score" title="Final Score" fmt="num2" />
  <Column id="Status" />
</DataTable>
