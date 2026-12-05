<script>
	import { ECharts, QueryLoad } from '@evidence-dev/core-components';
	import { chartTheme } from './chartTheme.js';

	export let data;
	export let title = 'Starting XI Matchup: Current Best Valid XI vs. Chimera Prophecy';
	export let height = '520px';

	function fmtCost(v) {
		const n = Number(v) || 0;
		if (Math.abs(n) < 1e-6) return '£0.0m';
		return n > 0 ? `+£${n.toFixed(1)}m` : `-£${Math.abs(n).toFixed(1)}m`;
	}

	function buildOption(rows, th) {
		const arr = Array.isArray(rows) ? rows : Array.from(rows || []);
		if (arr.length === 0) {
			return {
				title: {
					text: title,
					subtext: 'No XI matchup data for this gameweek',
					left: 10,
					top: 8,
					textStyle: { color: th.title, fontSize: 14 },
					subtextStyle: { color: th.subtext, fontSize: 11 }
				}
			};
		}

		const ordered = [...arr].sort((a, b) => Number(b.slot_order) - Number(a.slot_order));
		const maxScore = Math.max(
			...ordered.map((r) => Math.max(Number(r.cur_score) || 0, Number(r.opt_score) || 0)),
			1
		);

		const categories = ordered.map((r) => {
			const lock = r.is_lock === true || r.is_lock === 'True';
			return lock
				? `${r.slot} · ${r.opt_surname} (${r.opt_team_tla})`
				: `${r.slot} · ${r.cur_surname} → ${r.opt_surname}`;
		});

		const curSeries = ordered.map((r) => {
			const lock = r.is_lock === true || r.is_lock === 'True';
			const delta = Number(r.score_delta) || 0;
			return {
				value: Number(r.cur_score) || 0,
				itemStyle: {
					color: lock ? th.lockBarCur : delta > 10 ? th.gapRed : th.parityBlue,
					borderRadius: [0, 4, 4, 0]
				},
				raw: r
			};
		});

		const optSeries = ordered.map((r) => {
			const lock = r.is_lock === true || r.is_lock === 'True';
			return {
				value: Number(r.opt_score) || 0,
				itemStyle: {
					color: lock ? th.lockBarOpt : th.upgradeBar,
					borderRadius: [0, 4, 4, 0]
				},
				label: {
					color: lock ? th.lockText : th.upgradeText
				},
				raw: r
			};
		});

		return {
			backgroundColor: 'transparent',
			animationDuration: 350,
			title: {
				text: title,
				subtext: 'Emerald = Shared Core Lock · Red/Blue = Current Starter · Amber = Prophecy Upgrade',
				left: 8,
				top: 4,
				textStyle: { color: th.title, fontSize: 15, fontWeight: 700 },
				subtextStyle: { color: th.subtext, fontSize: 11 }
			},
			legend: {
				top: 46,
				left: 8,
				textStyle: { color: th.label, fontSize: 11 },
				data: ['Current Best XI', 'Prophecy XI']
			},
			grid: { left: 230, right: 155, top: 82, bottom: 34 },
			tooltip: {
				trigger: 'axis',
				axisPointer: { type: 'shadow' },
				backgroundColor: th.tooltipBg,
				borderColor: th.tooltipBorder,
				borderWidth: 1,
				textStyle: { color: th.tooltipText, fontSize: 12 },
				formatter: (params) => {
					const idx = params?.[0]?.dataIndex;
					if (idx === undefined || !ordered[idx]) return '';
					const r = ordered[idx];
					const lock = r.is_lock === true || r.is_lock === 'True';
					const forge = r.forge_classification
						? `<div style="margin-top:4px;color:${th.muted};font-size:11px">Scenario Forge: <strong style="color:${th.upgradeText}">${r.forge_classification} (${r.forge_robustness_pct}%)</strong></div>`
						: '';
					return `
						<div style="min-width:225px">
							<div style="font-weight:700;margin-bottom:4px;color:${lock ? th.positive : th.upgradeText}">${r.slot} · ${r.status_label}</div>
							<div>Current: <strong>${r.cur_surname}</strong> (${r.cur_team_tla}, £${Number(r.cur_price).toFixed(1)}m) → <strong>${Number(r.cur_score).toFixed(2)}</strong></div>
							<div>Prophecy: <strong>${r.opt_surname}</strong> (${r.opt_team_tla}, £${Number(r.opt_price).toFixed(1)}m) → <strong>${Number(r.opt_score).toFixed(2)}</strong></div>
							<div style="margin-top:6px;padding-top:5px;border-top:1px solid ${th.tooltipDivider}">
								Gain: <strong style="color:${th.positive}">+${Number(r.score_delta).toFixed(2)}</strong> &nbsp;|&nbsp; Cost Δ: <strong>${fmtCost(r.cost_delta)}</strong>
							</div>
							${forge}
						</div>
					`;
				}
			},
			xAxis: {
				type: 'value',
				max: Number((maxScore * 1.24).toFixed(2)),
				axisLabel: { color: th.subtext, fontSize: 10 },
				axisLine: { lineStyle: { color: th.axisLine } },
				splitLine: { lineStyle: { color: th.gridLine, type: 'dashed' } }
			},
			yAxis: {
				type: 'category',
				data: categories,
				axisLine: { show: false },
				axisTick: { show: false },
				axisLabel: {
					color: (val, idx) => {
						const r = ordered[idx];
						return r && (r.is_lock === true || r.is_lock === 'True') ? th.lockText : th.title;
					},
					fontSize: 11,
					fontWeight: 600
				}
			},
			series: [
				{
					name: 'Current Best XI',
					type: 'bar',
					barGap: '14%',
					barWidth: 13,
					data: curSeries
				},
				{
					name: 'Prophecy XI',
					type: 'bar',
					barWidth: 13,
					data: optSeries,
					label: {
						show: true,
						position: 'right',
						distance: 8,
						fontSize: 10.5,
						fontWeight: 700,
						formatter: (p) => {
							const r = ordered[p.dataIndex];
							const lock = r.is_lock === true || r.is_lock === 'True';
							if (lock) return `${Number(r.opt_score).toFixed(1)}  [LOCK]`;
							return `+${Number(r.score_delta).toFixed(1)} (${fmtCost(r.cost_delta)})`;
						}
					}
				}
			]
		};
	}
</script>

<div class="rounded-xl border border-base-300 bg-base-200 p-3 shadow-sm">
	<QueryLoad {data} let:loaded>
		<ECharts data={loaded} config={buildOption(loaded, $chartTheme)} {height} renderer="svg" />
	</QueryLoad>
</div>
