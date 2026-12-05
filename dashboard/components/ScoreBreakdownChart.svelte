<script>
	import { ECharts, QueryLoad } from '@evidence-dev/core-components';
	import { chartTheme } from './chartTheme.js';

	export let data;
	export let title = 'Chimera V3 Sovereign Trinity — Predicted Score Anatomy';
	export let subtitle =
		'Final_Score = Base TP + Captaincy Boost + Positional FDR Swing + SPP·√FDR + 0.80×Adjusted_Form';
	export let height = '540px';
	export let limit = 16;
	export let filterNames = null;

	function normalizeFilter(f) {
		if (!f) return null;
		const rawList = Array.isArray(f)
			? f
			: String(f)
					.replace(/^\(/, '')
					.replace(/\)$/, '')
					.split(',');
		const items = rawList
			.map((x) =>
				String(x ?? '')
					.trim()
					.replace(/^['"]|['"]$/g, '')
					.trim()
			)
			.filter(
				(x) =>
					x &&
					x !== 'undefined' &&
					x !== 'null' &&
					x !== '%' &&
					!x.toUpperCase().includes('SELECT NULL') &&
					!x.toUpperCase().includes('WHERE 1=0')
			);
		return items.length > 0 ? new Set(items) : null;
	}

	function esc(s) {
		return String(s ?? '')
			.replace(/&/g, '&amp;')
			.replace(/</g, '&lt;')
			.replace(/>/g, '&gt;');
	}

	function fmtSign(v) {
		const n = Number(v) || 0;
		return `${n >= 0 ? '+' : ''}${n.toFixed(1)}`;
	}

	function buildOption(rows, names, th) {
		const rawArr = Array.isArray(rows) ? rows : Array.from(rows || []);
		const filterSet = normalizeFilter(names);
		const matched = filterSet
			? rawArr.filter((r) => filterSet.has(String(r.surname)))
			: rawArr;
		const arr = (matched.length > 0 ? matched : rawArr).slice(0, Number(limit) || 16);
		if (arr.length === 0) {
			return {
				title: {
					text: title,
					subtext: 'No players available for selected filters',
					left: 12,
					top: 8,
					textStyle: { color: th.title, fontSize: 14 },
					subtextStyle: { color: th.subtext, fontSize: 11 }
				}
			};
		}

		const ordered = [...arr].reverse();

		const yLabels = ordered.map((r) => {
			const inPro = r.in_prophecy_xi === true || r.in_prophecy_xi === 'True';
			const inCur = r.in_current_squad === true || r.in_current_squad === 'True';
			const tag = inPro ? '★ ' : inCur ? '◆ ' : '';
			return `${tag}${r.surname} (${r.team_tla}, ${r.position}, £${Number(r.price).toFixed(1)}m)`;
		});

		const baseTp = ordered.map((r) => Number(r.base_tp_pts) || 0);
		const captBoost = ordered.map((r) => Math.max(0, Number(r.captaincy_pts) || 0));
		const fdrBoost = ordered.map((r) => Math.max(0, Number(r.fdr_swing_pts) || 0));
		const fdrPenalty = ordered.map((r) => Math.min(0, Number(r.fdr_swing_pts) || 0));
		const sppPts = ordered.map((r) => Number(r.spp_pts) || 0);
		const formPts = ordered.map((r) => Number(r.form_pts) || 0);

		const maxPositive = Math.max(
			...ordered.map(
				(_, i) => baseTp[i] + captBoost[i] + fdrBoost[i] + sppPts[i] + formPts[i]
			),
			40
		);
		const minNegative = Math.min(...fdrPenalty, 0);

		return {
			backgroundColor: 'transparent',
			animationDuration: 350,
			title: {
				text: title,
				subtext: subtitle,
				left: 8,
				top: 4,
				textStyle: { color: th.title, fontSize: 15, fontWeight: 700 },
				subtextStyle: { color: th.subtext, fontSize: 11 }
			},
			legend: {
				top: 48,
				left: 8,
				textStyle: { color: th.label, fontSize: 11 },
				itemWidth: 12,
				itemHeight: 10
			},
			grid: {
				left: 225,
				right: 115,
				top: 86,
				bottom: 36
			},
			tooltip: {
				trigger: 'axis',
				axisPointer: { type: 'shadow' },
				backgroundColor: th.tooltipBg,
				borderColor: th.tooltipBorder,
				borderWidth: 1,
				padding: [10, 14],
				textStyle: { color: th.tooltipText, fontSize: 12 },
				formatter: (params) => {
					const idx = params?.[0]?.dataIndex;
					if (idx === undefined || !ordered[idx]) return '';
					const r = ordered[idx];
					const swingCol = Number(r.fdr_swing_pts) >= 0 ? th.positive : th.negative;
					return `
						<div style="min-width:250px;font-family:Inter,system-ui,sans-serif">
							<div style="font-weight:700;font-size:14px;color:${th.title};margin-bottom:2px">
								${esc(r.surname)} <span style="color:${th.muted};font-weight:400">(${esc(r.team)} · ${esc(r.position)} · £${Number(r.price).toFixed(1)}m)</span>
							</div>
							<div style="font-size:11px;color:${th.muted};margin-bottom:8px">
								5-GW Effective FDR: <strong style="color:${th.title}">${Number(r.effective_fdr_5gw).toFixed(0)}</strong>
								&nbsp;·&nbsp; Multiplier: <strong style="color:${th.diamondText}">×${Number(r.fdr_multiplier).toFixed(3)}</strong>
							</div>
							<div style="border-top:1px solid ${th.tooltipDivider};padding-top:6px;line-height:1.6">
								<div style="display:flex;justify-content:space-between"><span style="color:${th.indigo}">■ Base TP (Season Points)</span><strong>${Number(r.base_tp_pts).toFixed(2)}</strong></div>
								<div style="display:flex;justify-content:space-between"><span style="color:${th.gold}">■ Captaincy Tier (${Number(r.captaincy_coef).toFixed(2)}×)</span><strong>${fmtSign(r.captaincy_pts)}</strong></div>
								<div style="display:flex;justify-content:space-between"><span style="color:${swingCol}">■ Positional FDR Swing</span><strong style="color:${swingCol}">${fmtSign(r.fdr_swing_pts)}</strong></div>
								<div style="display:flex;justify-content:space-between"><span style="color:${th.cyan}">■ Set Pieces (SPP=${Number(r.spp).toFixed(1)} × √FDR)</span><strong>${fmtSign(r.spp_pts)}</strong></div>
								<div style="display:flex;justify-content:space-between"><span style="color:${th.orange}">■ Retro Form (0.80 × ${Number(r.adjusted_form).toFixed(1)})</span><strong>${fmtSign(r.form_pts)}</strong></div>
							</div>
							<div style="border-top:1px solid ${th.tooltipBorder};margin-top:6px;padding-top:6px;display:flex;justify-content:space-between;font-size:13px">
								<span style="color:${th.label};font-weight:700">EXACT FINAL SCORE</span>
								<strong style="color:${th.positive}">${Number(r.final_score).toFixed(2)} (${Number(r.score_per_million).toFixed(1)}/£m)</strong>
							</div>
						</div>
					`;
				}
			},
			xAxis: {
				type: 'value',
				min: minNegative < -1 ? Math.floor(minNegative - 5) : 0,
				max: Math.ceil(maxPositive * 1.12),
				axisLabel: { color: th.subtext, fontSize: 10 },
				splitLine: { lineStyle: { color: th.gridLine, type: 'dashed' } },
				axisLine: { lineStyle: { color: th.axisLine } }
			},
			yAxis: {
				type: 'category',
				data: yLabels,
				axisLine: { show: false },
				axisTick: { show: false },
				axisLabel: {
					color: (val) =>
						val.startsWith('★') ? th.starText : val.startsWith('◆') ? th.diamondText : th.label,
					fontSize: 11,
					fontWeight: 600
				}
			},
			series: [
				{
					name: 'Base TP',
					type: 'bar',
					stack: 'pos',
					barWidth: 18,
					data: baseTp,
					itemStyle: { color: th.indigo }
				},
				{
					name: 'Captaincy Tier',
					type: 'bar',
					stack: 'pos',
					barWidth: 18,
					data: captBoost,
					itemStyle: { color: '#F59E0B' }
				},
				{
					name: 'Fixture Boost (+)',
					type: 'bar',
					stack: 'pos',
					barWidth: 18,
					data: fdrBoost,
					itemStyle: { color: '#10B981' }
				},
				{
					name: 'Set Pieces (SPP)',
					type: 'bar',
					stack: 'pos',
					barWidth: 18,
					data: sppPts,
					itemStyle: { color: '#06B6D4' }
				},
				{
					name: 'Retro Form',
					type: 'bar',
					stack: 'pos',
					barWidth: 18,
					data: formPts,
					itemStyle: { color: '#F97316', borderRadius: [0, 4, 4, 0] },
					label: {
						show: true,
						position: 'right',
						distance: 8,
						color: th.title,
						fontSize: 11,
						fontWeight: 700,
						formatter: (p) => {
							const r = ordered[p.dataIndex];
							return `${Number(r.final_score).toFixed(1)}  (${Number(r.score_per_million).toFixed(1)}/£m)`;
						}
					}
				},
				{
					name: 'Fixture Penalty (-)',
					type: 'bar',
					stack: 'neg',
					barWidth: 18,
					data: fdrPenalty,
					itemStyle: { color: '#EF4444', borderRadius: [4, 0, 0, 4] }
				}
			]
		};
	}
</script>

<div class="rounded-xl border border-base-300 bg-base-200 p-3 shadow-sm">
	<QueryLoad {data} let:loaded>
		<ECharts
			data={loaded}
			config={buildOption(loaded, filterNames, $chartTheme)}
			{height}
			renderer="svg"
		/>
	</QueryLoad>
</div>
