---
title: Fixture Horizon Matrix
---

```sql gw_options
select gw, gw_label
from fpl.gw_summary
order by gw desc
```

```sql scale_options
select 'ranked' as code, 'Per-GW Gaussian Rank (Solver 1:1)' as label, 1 as ord
union all
select 'quantile', 'Raw FFS · 5-GW Quantile Viridis', 2
union all
select 'symmetric', 'Raw FFS · Symmetric Linear (1000–1400)', 3
```

```sql meta
select * from fpl.config_meta
```

```sql gw_fixtures
select *
from fpl.fixtures
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
order by team_tla asc, fixture_gw_num asc
```

```sql stale_audit
select
    count(distinct case when is_upcoming = false then fixture_gw end) as filtered_past_gws,
    count(distinct case when is_upcoming = true then fixture_gw end) as active_horizon_gws,
    round(min(case when is_upcoming then weighted_ranked_fdr_a end), 0) as easiest_att_fdr,
    round(max(case when is_upcoming then weighted_ranked_fdr_a end), 0) as hardest_att_fdr,
    round(min(case when is_upcoming then weighted_ranked_fdr_d end), 0) as easiest_def_fdr,
    round(max(case when is_upcoming then weighted_ranked_fdr_d end), 0) as hardest_def_fdr
from fpl.fixtures
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
```

```sql fdr_distribution
with bins as (
    select unnest(generate_series(1000, 1375, 25)) as bin_start
),
metrics as (
    select 'FDR_A (Attacking)' as Metric
    union all
    select 'FDR_D (Defensive)' as Metric
),
grid as (
    select b.bin_start, m.Metric
    from bins b
    cross join metrics m
),
counts as (
    select cast(floor(fdr_a / 25.0) * 25 as integer) as bin_start, 'FDR_A (Attacking)' as Metric, count(*) as Fixtures
    from fpl.fixtures
    group by 1
    union all
    select cast(floor(fdr_d / 25.0) * 25 as integer) as bin_start, 'FDR_D (Defensive)' as Metric, count(*) as Fixtures
    from fpl.fixtures
    group by 1
)
select
    g.bin_start,
    cast(g.bin_start as varchar) || '–' || cast(g.bin_start + 24 as varchar) as FDR_Band,
    g.Metric,
    coalesce(c.Fixtures, 0) as Fixtures
from grid g
left join counts c
  on g.bin_start = c.bin_start and g.Metric = c.Metric
order by g.bin_start asc, g.Metric asc
```

```sql fdr_dist_stats
select
    'FDR_A (MID/FWD)' as Metric,
    count(*) as N_Fixtures,
    round(avg(fdr_a), 1) as Mean,
    round(percentile_cont(0.50) within group (order by fdr_a), 0) as Median,
    round(stddev_samp(fdr_a), 1) as Std_Dev,
    round(percentile_cont(0.10) within group (order by fdr_a), 0) as P10,
    round(percentile_cont(0.90) within group (order by fdr_a), 0) as P90,
    round(100.0 * avg(case when fdr_a > 1250 then 1.0 else 0.0 end), 1) as Pct_Over_1250
from fpl.fixtures
union all
select
    'FDR_D (GKP/DEF)' as Metric,
    count(*) as N_Fixtures,
    round(avg(fdr_d), 1) as Mean,
    round(percentile_cont(0.50) within group (order by fdr_d), 0) as Median,
    round(stddev_samp(fdr_d), 1) as Std_Dev,
    round(percentile_cont(0.10) within group (order by fdr_d), 0) as P10,
    round(percentile_cont(0.90) within group (order by fdr_d), 0) as P90,
    round(100.0 * avg(case when fdr_d > 1250 then 1.0 else 0.0 end), 1) as Pct_Over_1250
from fpl.fixtures
```

```sql red_zone_pool
select
    surname as Player,
    team_tla as Club,
    position as Pos,
    price as Price,
    round(effective_fdr_5gw, 1) as Eff_FDR_5GW,
    round(raw_effective_fdr_5gw, 1) as Raw_FDR_5GW,
    round(fdr_multiplier, 3) as FDR_Mult,
    round(fdr_swing_pts, 2) as FDR_Penalty,
    round(final_score, 2) as Final_Score,
    squad_role as Squad_Role
from fpl.players
where gw = coalesce(try_cast('${inputs.gw.value}' as integer), (select latest_gw from fpl.config_meta))
  and in_red_zone = true
  and tp > 0
order by final_score desc
```

# BIFURCATED 5-GW FIXTURE HORIZON MATRIX

<p class="text-sm text-base-content-muted mb-4">
  Canonical BAMF FDR spans <strong>1000–1400</strong> (theoretical midpoint <strong>1200</strong>, <strong>Higher = Harder</strong>).
  Because raw FFS ratings are <strong>non-normal, skewed, and positionally offset</strong> (<code>FDR_A</code> mean <code>1162</code> vs <code>FDR_D</code> mean <code>1196</code>, with a massive plateau at <code>1201</code>),
  both <code>bamf finalize</code> and <code>bamf forge</code> normalize fixtures via <strong><code>{meta[0]?.fdr_ranking_mode}</code></strong> (<code>N({meta[0]?.fdr_rank_center}, {meta[0]?.fdr_rank_scale}²)</code> per GW) before applying temporal weights <code>[{meta[0]?.fixture_weights_str}]</code>.
  Attackers evaluate <code>FDR_A</code> (<code>exp = {meta[0]?.fdr_att_exponent}</code>); Defenders evaluate <code>FDR_D</code> (<code>exp = {meta[0]?.fdr_def_exponent}</code>).
</p>

<div class="flex flex-wrap items-center gap-4 mb-4">
  <Dropdown data={gw_options} name="gw" value="gw" label="gw_label" order="gw desc" defaultValue="latest" title="Gameweek Vault">
    <DropdownOption value="latest" valueLabel="Latest GW" />
  </Dropdown>
  <ButtonGroup data={scale_options} name="fdr_scale" value="code" label="label" order="ord asc" defaultValue="ranked" title="FDR Display & Viridis Scaling" />
</div>

<Grid cols=4>
  <BigValue data={stale_audit} value="active_horizon_gws" title="Forward GWs Active" fmt="num0" />
  <BigValue data={stale_audit} value="filtered_past_gws" title="Stale Past GWs Purged" fmt="num0" />
  <BigValue data={stale_audit} value="easiest_att_fdr" title="Best Ranked Attacking FDR" fmt="num0" />
  <BigValue data={stale_audit} value="easiest_def_fdr" title="Best Ranked Defensive FDR" fmt="num0" />
</Grid>

<Grid cols=2>
  <FixtureHorizonHeatmap
    data={gw_fixtures}
    metric="fdr_a"
    scaleMode={inputs.fdr_scale?.value || 'ranked'}
    title="Attacking Schedule Ease (FDR_A — MID & FWD)"
    height="700px"
  />
  <FixtureHorizonHeatmap
    data={gw_fixtures}
    metric="fdr_d"
    scaleMode={inputs.fdr_scale?.value || 'ranked'}
    title="Defensive Schedule Ease (FDR_D — GKP & DEF)"
    height="700px"
  />
</Grid>

---

## Empirical FDR Distribution Audit (All Season Vaults — Why Linear 1000–1400 Compresses the Middle)

<div class="rounded-xl border border-base-300 bg-base-200 p-3 shadow-sm mb-4">
  <BarChart
    data={fdr_distribution}
    x="FDR_Band"
    y="Fixtures"
    series="Metric"
    type="grouped"
    sort={false}
    title="Empirical Distribution of FDR_A vs. FDR_D (25-Point Buckets Across All Gameweeks)"
    subtitle="Notice the massive neutral plateau at 1200–1224, near-empty 1225–1249 cliff for FDR_A, and right-skewed elite tail >1250"
    colorPalette={['#22A884', '#414487']}
    renderer="svg"
  />
</div>

<DataTable data={fdr_dist_stats} rows=4 search={false} downloadable={false}>
  <Column id="Metric" />
  <Column id="N_Fixtures" title="Samples" fmt="num0" />
  <Column id="Mean" fmt="num1" />
  <Column id="Median" fmt="num0" />
  <Column id="Std_Dev" title="Std Dev" fmt="num1" />
  <Column id="P10" fmt="num0" />
  <Column id="P90" fmt="num0" />
  <Column id="Pct_Over_1250" title="% Red Zone (>1250)" fmt={'0.0"%"'} />
</DataTable>

---

## Red Zone Risk Monitor

<p class="text-sm text-base-content-muted mb-3">
  Active players with <code>Effective_FDR_Horizon_5GW &gt; {meta[0]?.red_zone_threshold}</code>. The Chimera MILP enforces <code>red_zone_limit &lt;= {meta[0]?.red_zone_limit}</code> starters from this brutal-fixture cohort:
</p>

<DataTable data={red_zone_pool} rows=15 search={true} emptySet="pass" emptyMessage="No active players exceed the Red Zone FDR threshold this gameweek.">
  <Column id="Player" />
  <Column id="Club" />
  <Column id="Pos" />
  <Column id="Price" fmt={'"£"0.0"m"'} />
  <Column id="Eff_FDR_5GW" title="Solver FDR" fmt="num1" />
  <Column id="Raw_FDR_5GW" title="Raw FFS" fmt="num1" />
  <Column id="FDR_Mult" title="FDR ×" fmt="0.000" />
  <Column id="FDR_Penalty" title="FDR Impact" fmt="+0.00;-0.00;0.00" />
  <Column id="Final_Score" title="Final Score" fmt="num2" />
  <Column id="Squad_Role" title="Role" />
</DataTable>
