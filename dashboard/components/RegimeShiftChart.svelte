<script>
	import { ECharts, QueryLoad } from '@evidence-dev/core-components';
	import { chartTheme } from './chartTheme.js';

	export let data;
	export let title = 'Regime Shift: Fixture-Neutral Talent vs. Chimera V3 Schedule-Weighted Score';
	export let height = '540px';
	export let highlight = [];

	function normalizeHighlights(h) {
		if (!h) return new Set();
		const rawList = Array.isArray(h)
			? h
			: String(h)
					.replace(/^\(/, '')
					.replace(/\)$/, '')
					.split(',');
		return new Set(
			rawList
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
						!x.toUpperCase().includes('SELECT NULL')
				)
		);
	}

	function buildOption(rows, th) {
		const arr = Array.isArray(rows) ? rows : Array.from(rows || []);
		if (arr.length === 0) {
			return {
				title: {
					text: title,
					subtext: 'No challengers matching filter',
					left: 10,
					top: 8,
					textStyle: { color: th.title, fontSize: 14 },
					subtextStyle: { color: th.subtext, fontSize: 11 }
				}
			};
		}

		const hlSet = normalizeHighlights(highlight);
		const ordered = [...arr].slice(0, 16).reverse();

		const maxFinal = Math.max(...ordered.map((r) => Number(r.final_score) || 0), 1);
		const maxNeutral = Math.max(...ordered.map((r) => Number(r.neutral_fdr_score) || 0), 1);
		const maxFlat = Math.max(...ordered.map((r) => Number(r.flat_horizon_score) || 0), 1);

		const yLabels = ordered.map((r) => {
			const inPro = r.in_prophecy_xi === true || r.in_prophecy_xi === 'True';
			const inCur = r.in_current_squad === true || r.in_current_squad === 'True';
			const tag = inPro ? ' [OPT]' : inCur ? ' [CUR]' : '';
			return `${r.surname} (${r.team_tla}, £${Number(r.price).toFixed(1)}m)${tag}`;
		});

		const neutralPts = [];
		const flatPts = [];
		const finalPts = [];
		const labelPts = [];
		const segmentData = [];

		ordered.forEach((r, idx) => {
			const xNeu = Number(((Number(r.neutral_fdr_score) / maxNeutral) * 100).toFixed(1));
			const xFlat = Number(((Number(r.flat_horizon_score) / maxFlat) * 100).toFixed(1));
			const xFin = Number(((Number(r.final_score) / maxFinal) * 100).toFixed(1));
			const xRight = Math.max(xNeu, xFlat, xFin);
			const isHl = hlSet.has(r.surname);

			neutralPts.push({ value: [xNeu, idx], raw: r });
			flatPts.push({ value: [xFlat, idx], raw: r });
			finalPts.push({
				value: [xFin, idx],
				raw: r,
				itemStyle: isHl
					? { color: th.highlight, borderColor: th.title, borderWidth: 2 }
					: undefined
			});
			const shift = Number(r.fdr_rank_shift) || 0;
			labelPts.push({
				value: [xRight, idx],
				raw: r,
				label: {
					color: shift > 0 ? th.positive : shift < 0 ? th.negative : th.muted
				}
			});
			segmentData.push([xNeu, xFin, idx, shift, isHl ? 1 : 0]);
		});

		const minX = Math.max(
			0,
			Math.floor(
				Math.min(
					...neutralPts.map((p) => p.value[0]),
					...finalPts.map((p) => p.value[0])
				) - 8
			)
		);

		return {
			backgroundColor: 'transparent',
			animationDuration: 350,
			title: {
				text: title,
				subtext: 'Index = % of #1 in Position · Green Segment = Boosted by Soft Upcoming Fixtures · Red = Penalized by Tough Run',
				left: 8,
				top: 4,
				textStyle: { color: th.title, fontSize: 14.5, fontWeight: 700 },
				subtextStyle: { color: th.subtext, fontSize: 10.5 }
			},
			legend: {
				top: 46,
				left: 8,
				textStyle: { color: th.label, fontSize: 11 },
				data: ['Fixture-Neutral Talent', 'Flat 5-GW Horizon', 'Chimera V3 (Front-Loaded)']
			},
			grid: { left: 225, right: 115, top: 82, bottom: 38 },
			tooltip: {
				trigger: 'item',
				backgroundColor: th.tooltipBg,
				borderColor: th.tooltipBorder,
				borderWidth: 1,
				textStyle: { color: th.tooltipText, fontSize: 12 },
				formatter: (p) => {
					const r = p?.data?.raw;
					if (!r) return '';
					const shift = Number(r.fdr_rank_shift) || 0;
					const sCol = shift > 0 ? th.positive : shift < 0 ? th.negative : th.muted;
					return `
						<div style="min-width:230px">
							<strong style="font-size:13px">${r.surname}</strong> (${r.team_tla} · £${Number(r.price).toFixed(1)}m)<br/>
							<div style="margin-top:5px;line-height:1.55">
								Fixture-Neutral: <strong>${Number(r.neutral_fdr_score).toFixed(1)}</strong> (#${r.neutral_fdr_rank})<br/>
								Flat 5-GW Horizon: <strong>${Number(r.flat_horizon_score).toFixed(1)}</strong> (#${r.flat_horizon_rank})<br/>
								Chimera V3 Active: <strong style="color:${th.upgradeText}">${Number(r.final_score).toFixed(1)}</strong> (#${r.pos_rank})<br/>
								Schedule Rank Shift: <strong style="color:${sCol}">#${r.neutral_fdr_rank} → #${r.pos_rank} (${shift >= 0 ? '+' : ''}${shift})</strong><br/>
								5-GW FDR: <strong>${Number(r.effective_fdr_5gw).toFixed(0)}</strong> · Flat: <strong>${Number(r.flat_5gw_fdr).toFixed(0)}</strong>
							</div>
						</div>
					`;
				}
			},
			xAxis: {
				type: 'value',
				min: minX,
				max: 112,
				name: 'Score Index (% of Positional #1)',
				nameLocation: 'middle',
				nameGap: 24,
				nameTextStyle: { color: th.subtext, fontSize: 10.5 },
				axisLabel: { color: th.subtext, fontSize: 10, formatter: '{value}%' },
				axisLine: { lineStyle: { color: th.axisLine } },
				splitLine: { lineStyle: { color: th.gridLine, type: 'dashed' } }
			},
			yAxis: {
				type: 'category',
				data: yLabels,
				axisLine: { show: false },
				axisTick: { show: false },
				axisLabel: {
					fontSize: 11,
					fontWeight: 600,
					color: (val, idx) => {
						const r = ordered[idx];
						if (r && hlSet.has(r.surname)) return th.highlight;
						if (val.includes('[OPT]')) return th.lockText;
						if (val.includes('[CUR]')) return th.diamondText;
						return th.label;
					}
				}
			},
			series: [
				{
					type: 'custom',
					silent: true,
					z: 2,
					renderItem: (params, api) => {
						const x1 = api.value(0);
						const x2 = api.value(1);
						const y = api.value(2);
						const p1 = api.coord([x1, y]);
						const p2 = api.coord([x2, y]);
						const delta = x2 - x1;
						const col = delta > 0.8 ? th.positive : delta < -0.8 ? th.negative : th.muted;
						return {
							type: 'line',
							shape: { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1] },
							style: { stroke: col, lineWidth: 3, opacity: 0.9 }
						};
					},
					data: segmentData
				},
				{
					name: 'Fixture-Neutral Talent',
					type: 'scatter',
					symbolSize: 10,
					z: 4,
					itemStyle: { color: th.diamondBorder, borderColor: th.pointBorder, borderWidth: 1.5 },
					data: neutralPts
				},
				{
					name: 'Flat 5-GW Horizon',
					type: 'scatter',
					symbol: 'rect',
					symbolSize: 8,
					z: 4,
					itemStyle: { color: th.purple, borderColor: th.pointBorder, borderWidth: 1 },
					data: flatPts
				},
				{
					name: 'Chimera V3 (Front-Loaded)',
					type: 'scatter',
					symbol: 'diamond',
					symbolSize: 13,
					z: 6,
					itemStyle: { color: th.upgradeBar, borderColor: th.pointBorder, borderWidth: 1.5 },
					data: finalPts
				},
				{
					type: 'scatter',
					symbolSize: 0,
					silent: true,
					z: 7,
					data: labelPts,
					label: {
						show: true,
						position: 'right',
						distance: 12,
						fontSize: 10.5,
						fontWeight: 700,
						formatter: (p) => {
							const r = p.data.raw;
							const shift = Number(r.fdr_rank_shift) || 0;
							const arrow = shift > 0 ? ' ▲' : shift < 0 ? ' ▼' : ' =';
							return `#${r.neutral_fdr_rank}→#${r.pos_rank}${arrow}`;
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
