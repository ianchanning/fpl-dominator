<script>
	import { ECharts, QueryLoad } from '@evidence-dev/core-components';
	import { chartTheme } from './chartTheme.js';

	export let data;
	export let position = 'ALL';
	export let title = '';
	export let subtitle = '';
	export let height = '430px';
	export let compact = false;

	const STAR_PATH =
		'path://M0,-10 L2.9,-3.2 L10,-3.2 L4.3,1.2 L6.5,8.2 L0,4 L-6.5,8.2 L-4.3,1.2 L-10,-3.2 L-2.9,-3.2 Z';

	function esc(s) {
		return String(s ?? '')
			.replace(/&/g, '&amp;')
			.replace(/</g, '&lt;')
			.replace(/>/g, '&gt;');
	}

	function fmtSign(v, decimals = 1) {
		const n = Number(v) || 0;
		return `${n >= 0 ? '+' : ''}${n.toFixed(decimals)}`;
	}

	function buildOption(rows, th) {
		const all = Array.isArray(rows) ? rows : Array.from(rows || []);
		const filtered = all.filter((r) => {
			const posOk = position === 'ALL' || r.position === position;
			return posOk && Number(r.tp) > 0 && Number(r.final_score) > 0;
		});

		if (filtered.length === 0) {
			return {
				title: {
					text: title || `${position} Value Landscape`,
					subtext: 'No active players matching filter',
					left: 12,
					top: 8,
					textStyle: { color: th.title, fontSize: 14 },
					subtextStyle: { color: th.subtext, fontSize: 11 }
				}
			};
		}

		const prices = filtered.map((r) => Number(r.price));
		const scores = filtered.map((r) => Number(r.final_score));
		const forms = filtered.map((r) => Number(r.adjusted_form) || 0);

		const minP = Math.min(...prices);
		const maxP = Math.max(...prices);
		const minS = Math.min(...scores);
		const maxS = Math.max(...scores);
		const xPad = Math.max(0.35, (maxP - minP) * 0.12);
		const yPad = Math.max(4, (maxS - minS) * 0.14);
		const maxForm = Math.max(25, ...forms);

		const topByScore = new Set(
			[...filtered]
				.sort((a, b) => Number(b.final_score) - Number(a.final_score))
				.slice(0, compact ? 5 : 9)
				.map((r) => `${r.surname}|${r.team_tla}`)
		);
		const topByPrice = new Set(
			[...filtered]
				.sort((a, b) => Number(b.price) - Number(a.price))
				.slice(0, 2)
				.map((r) => `${r.surname}|${r.team_tla}`)
		);

		const frontier = filtered
			.filter((r) => r.is_pareto_frontier === true || r.is_pareto_frontier === 'True')
			.sort((a, b) => Number(a.pareto_order) - Number(b.pareto_order))
			.map((r) => [Number(r.price), Number(r.final_score)]);

		const toPoint = (r) => ({
			value: [
				Number(r.price),
				Number(r.final_score),
				Number(r.adjusted_form) || 0,
				Number(r.spp) || 0
			],
			raw: r
		});

		const prophecyPts = [];
		const currentOnlyPts = [];
		const poolPts = [];

		for (const r of filtered) {
			const inPro = r.in_prophecy_xi === true || r.in_prophecy_xi === 'True';
			const inCur = r.in_current_squad === true || r.in_current_squad === 'True';
			if (inPro) {
				prophecyPts.push(toPoint(r));
			} else if (inCur) {
				currentOnlyPts.push(toPoint(r));
			} else {
				poolPts.push(toPoint(r));
			}
		}

		const activeLabel = title || (position === 'ALL' ? 'All Positions' : position);

		return {
			backgroundColor: 'transparent',
			animationDuration: 350,
			title: {
				text: `${activeLabel}  (${filtered.length} Active)`,
				subtext: subtitle || 'Dashed Curve = Value Pareto Frontier · Size ∝ SPP · Color = Adjusted Form',
				left: 10,
				top: 4,
				textStyle: { color: th.title, fontSize: compact ? 13 : 15, fontWeight: 700 },
				subtextStyle: { color: th.subtext, fontSize: compact ? 10 : 11 }
			},
			grid: {
				left: compact ? 48 : 56,
				right: compact ? 22 : 76,
				top: compact ? 60 : 68,
				bottom: 44
			},
			legend: compact
				? { show: false }
				: {
						top: 34,
						right: 84,
						textStyle: { color: th.label, fontSize: 11 },
						itemWidth: 14,
						itemHeight: 10
					},
			tooltip: {
				trigger: 'item',
				backgroundColor: th.tooltipBg,
				borderColor: th.tooltipBorder,
				borderWidth: 1,
				padding: [10, 14],
				textStyle: { color: th.tooltipText, fontSize: 12 },
				formatter: (params) => {
					const r = params?.data?.raw;
					if (!r) return '';
					const inPro = r.in_prophecy_xi === true || r.in_prophecy_xi === 'True';
					const inCur = r.in_current_squad === true || r.in_current_squad === 'True';
					const onFront = r.is_pareto_frontier === true || r.is_pareto_frontier === 'True';
					const redZone = r.in_red_zone === true || r.in_red_zone === 'True';
					const badge = inPro
						? `<span style="color:${th.starText};font-weight:700">★ PROPHECY XI</span>`
						: inCur
							? `<span style="color:${th.diamondText};font-weight:700">◆ CURRENT SQUAD</span>`
							: `<span style="color:${th.muted}">MARKET POOL</span>`;
					const frontBadge = onFront
						? `<span style="color:${th.positive};font-weight:700">⚡ ON PARETO FRONTIER</span>`
						: `<span style="color:${th.muted}">Gap to frontier: -${Number(r.pareto_gap).toFixed(1)}</span>`;
					const fdrColor = redZone
						? th.negative
						: Number(r.effective_fdr_5gw) <= 1160
							? th.positive
							: th.label;
					const swingCol = Number(r.fdr_swing_pts) >= 0 ? th.positive : th.negative;

					return `
						<div style="min-width:235px;font-family:Inter,system-ui,sans-serif">
							<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">
								<strong style="font-size:14px;color:${th.title}">${esc(r.surname)}</strong>
								<span style="color:${th.muted};font-size:11px">${esc(r.team_tla)} · ${esc(r.position)} · £${Number(r.price).toFixed(1)}m</span>
							</div>
							<div style="font-size:11px;margin-bottom:8px">${badge} &nbsp;|&nbsp; ${frontBadge}</div>
							<div style="border-top:1px solid ${th.tooltipDivider};padding-top:6px;font-size:12px;line-height:1.55">
								<div style="display:flex;justify-content:space-between">
									<span style="color:${th.muted}">Final Score (V3)</span>
									<strong style="color:${th.title}">${Number(r.final_score).toFixed(2)} <span style="color:${th.muted};font-weight:400">(${Number(r.score_per_million).toFixed(1)}/£m)</span></strong>
								</div>
								<div style="display:flex;justify-content:space-between">
									<span style="color:${th.indigo}">▸ Base TP</span>
									<span>${Number(r.base_tp_pts).toFixed(1)}</span>
								</div>
								${
									Math.abs(Number(r.captaincy_pts)) > 0.01
										? `<div style="display:flex;justify-content:space-between"><span style="color:${th.gold}">▸ Captaincy (${Number(r.captaincy_coef).toFixed(2)}×)</span><span style="color:${th.gold}">${fmtSign(r.captaincy_pts)}</span></div>`
										: ''
								}
								<div style="display:flex;justify-content:space-between">
									<span style="color:${swingCol}">▸ FDR Swing (×${Number(r.fdr_multiplier).toFixed(3)})</span>
									<span style="color:${swingCol}">${fmtSign(r.fdr_swing_pts)}</span>
								</div>
								<div style="display:flex;justify-content:space-between">
									<span style="color:${th.cyan}">▸ Set Pieces (SPP=${Number(r.spp).toFixed(1)})</span>
									<span>${fmtSign(r.spp_pts)}</span>
								</div>
								<div style="display:flex;justify-content:space-between">
									<span style="color:${th.orange}">▸ Retro Form (Adj=${Number(r.adjusted_form).toFixed(1)})</span>
									<span>${fmtSign(r.form_pts)}</span>
								</div>
							</div>
							<div style="border-top:1px solid ${th.tooltipDivider};margin-top:6px;padding-top:5px;font-size:11px;display:flex;justify-content:space-between">
								<span style="color:${th.muted}">5-GW Effective FDR</span>
								<strong style="color:${fdrColor}">${Number(r.effective_fdr_5gw).toFixed(0)} ${redZone ? '(RED ZONE)' : ''}</strong>
							</div>
						</div>
					`;
				}
			},
			xAxis: {
				type: 'value',
				name: 'Price (£m)',
				nameLocation: 'middle',
				nameGap: 26,
				min: Number((minP - xPad * 0.6).toFixed(1)),
				max: Number((maxP + xPad).toFixed(1)),
				nameTextStyle: { color: th.subtext, fontSize: 11 },
				axisLabel: { color: th.subtext, fontSize: 10, formatter: '£{value}m' },
				axisLine: { lineStyle: { color: th.axisLine } },
				splitLine: { lineStyle: { color: th.gridLine, type: 'dashed' } }
			},
			yAxis: {
				type: 'value',
				name: 'Final Score',
				nameTextStyle: { color: th.subtext, fontSize: 11 },
				min: Math.max(0, Math.floor(minS - yPad * 0.5)),
				max: Math.ceil(maxS + yPad),
				axisLabel: { color: th.subtext, fontSize: 10 },
				axisLine: { lineStyle: { color: th.axisLine } },
				splitLine: { lineStyle: { color: th.gridLine, type: 'dashed' } }
			},
			visualMap: {
				show: !compact,
				dimension: 2,
				min: 0,
				max: Math.ceil(maxForm),
				right: 4,
				top: 76,
				bottom: 48,
				itemWidth: 12,
				text: ['Hot Form', 'Cold'],
				textStyle: { color: th.subtext, fontSize: 10 },
				inRange: {
					color: th.viridisRamp
				},
				seriesIndex: [1, 2, 3]
			},
			series: [
				{
					name: 'Value Pareto Frontier',
					type: 'line',
					data: frontier,
					symbol: 'none',
					silent: true,
					z: 2,
					lineStyle: {
						color: th.frontierLine,
						width: 1.7,
						type: 'dashed',
						opacity: 0.85
					}
				},
				{
					name: 'Pool (Size ∝ SPP)',
					type: 'scatter',
					data: poolPts,
					z: 3,
					symbolSize: (val) => Math.min(28, 9 + (Number(val[3]) || 0) * 2.0),
					itemStyle: {
						opacity: 0.88,
						borderColor: th.pointBorder,
						borderWidth: 1
					},
					label: {
						show: true,
						position: 'top',
						distance: 5,
						color: th.label,
						fontSize: compact ? 9.5 : 10.5,
						formatter: (p) => {
							const r = p.data.raw;
							const key = `${r.surname}|${r.team_tla}`;
							const isFront = r.is_pareto_frontier === true || r.is_pareto_frontier === 'True';
							return topByScore.has(key) || topByPrice.has(key) || (!compact && isFront)
								? r.surname
								: '';
						}
					},
					labelLayout: { hideOverlap: true }
				},
				{
					name: 'Current Squad (◆)',
					type: 'scatter',
					data: currentOnlyPts,
					symbol: 'diamond',
					z: 5,
					symbolSize: (val) => Math.min(30, 15 + (Number(val[3]) || 0) * 1.4),
					itemStyle: {
						borderColor: th.diamondBorder,
						borderWidth: 2.2
					},
					label: {
						show: true,
						position: 'right',
						distance: 6,
						color: th.diamondText,
						fontWeight: 700,
						fontSize: compact ? 10 : 11,
						formatter: (p) => `${p.data.raw.surname} ◆`
					},
					labelLayout: { hideOverlap: true }
				},
				{
					name: 'Prophecy XI (★)',
					type: 'scatter',
					data: prophecyPts,
					symbol: STAR_PATH,
					z: 7,
					symbolSize: (val) => Math.min(34, 21 + (Number(val[3]) || 0) * 1.5),
					itemStyle: {
						borderColor: th.starBorder,
						borderWidth: 1.8
					},
					label: {
						show: true,
						position: 'top',
						distance: 7,
						color: th.starText,
						fontWeight: 700,
						fontSize: compact ? 10.5 : 11.5,
						formatter: (p) => `${p.data.raw.surname} ★`
					},
					labelLayout: { hideOverlap: true }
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
