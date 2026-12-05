<script>
	import { ECharts, QueryLoad } from '@evidence-dev/core-components';
	import {
		VIRIDIS_R_RGB,
		chartTheme,
		contrastTextForRgb,
		interpolateViridisUnit
	} from './chartTheme.js';

	export let data;
	export let metric = 'fdr_a';
	export let title = 'Attacking Fixture Difficulty (FDR_A — MID & FWD)';
	export let height = '680px';
	export let scaleMode = 'ranked';

	function empiricalPercentile(val, sortedVals) {
		if (!sortedVals.length) return 0.5;
		let less = 0;
		let equal = 0;
		for (const x of sortedVals) {
			if (x < val) less += 1;
			else if (x === val) equal += 1;
		}
		return (less + 0.5 * equal) / sortedVals.length;
	}

	function buildOption(rows, mode, th) {
		const all = Array.isArray(rows) ? rows : Array.from(rows || []);
		const upcoming = all.filter((r) => r.is_upcoming === true || r.is_upcoming === 'True');
		if (upcoming.length === 0) {
			return {
				title: {
					text: title,
					subtext: 'No upcoming fixtures available',
					left: 10,
					top: 8,
					textStyle: { color: th.title, fontSize: 14 },
					subtextStyle: { color: th.subtext, fontSize: 11 }
				}
			};
		}

		const isAtt = metric === 'fdr_a';
		const isRanked = mode === 'ranked';
		const isQuantile = mode === 'quantile';
		const rkCol = isAtt ? 'ranked_fdr_a' : 'ranked_fdr_d';
		const wRawCol = isAtt ? 'weighted_fdr_a' : 'weighted_fdr_d';
		const fRawCol = isAtt ? 'flat_fdr_a' : 'flat_fdr_d';
		const wRkCol = isAtt ? 'weighted_ranked_fdr_a' : 'weighted_ranked_fdr_d';
		const fRkCol = isAtt ? 'flat_ranked_fdr_a' : 'flat_ranked_fdr_d';
		const proCol = isAtt ? 'in_prophecy_att' : 'in_prophecy_def';
		const curCol = isAtt ? 'in_current_att' : 'in_current_def';

		const gwMap = new Map();
		for (const r of upcoming) {
			const gNum = Number(r.fixture_gw_num);
			if (!gwMap.has(gNum)) {
				gwMap.set(gNum, {
					gw: r.fixture_gw,
					num: gNum,
					weight: Number(r.horizon_weight_pct) || 0
				});
			}
		}
		const gwCols = [...gwMap.values()].sort((a, b) => a.num - b.num);
		const xLabels = [
			...gwCols.map((g) => `${g.gw}\n(${g.weight.toFixed(0)}%)`),
			'WTD\n5GW',
			'FLAT\n5GW'
		];

		const byTeam = new Map();
		const singleMatchVals = [];
		const perGwVals = new Map();
		for (const r of upcoming) {
			const tla = r.team_tla;
			const gNum = Number(r.fixture_gw_num);
			const rawV = Number(r[metric]) || 1200;
			const rkV = Number(r[rkCol]) || rawV;
			const activeV = isRanked ? rkV : rawV;
			singleMatchVals.push(activeV);
			if (!perGwVals.has(gNum)) perGwVals.set(gNum, []);
			perGwVals.get(gNum).push(activeV);

			if (!byTeam.has(tla)) {
				const wRaw = Number(r[wRawCol]) || 1200;
				const fRaw = Number(r[fRawCol]) || 1200;
				const wRk = Number(r[wRkCol]) || wRaw;
				const fRk = Number(r[fRkCol]) || fRaw;
				byTeam.set(tla, {
					tla,
					wRaw,
					fRaw,
					wRk,
					fRk,
					wFdr: isRanked ? wRk : wRaw,
					fFdr: isRanked ? fRk : fRaw,
					inPro: r[proCol] === true || r[proCol] === 'True',
					inCur: r[curCol] === true || r[curCol] === 'True',
					cells: new Map()
				});
			}
			byTeam.get(tla).cells.set(gNum, {
				rawVal: rawV,
				rkVal: rkV,
				val: activeV,
				matchup: r.matchup_label
			});
		}

		const sortedSingle = [...singleMatchVals].sort((a, b) => a - b);
		const sortedByGw = new Map();
		for (const [gNum, arr] of perGwVals.entries()) {
			sortedByGw.set(
				gNum,
				[...arr].sort((a, b) => a - b)
			);
		}
		const teams = [...byTeam.values()].sort((a, b) => b.wFdr - a.wFdr);
		const sortedWtd = teams.map((t) => t.wFdr).sort((a, b) => a - b);
		const sortedFlat = teams.map((t) => t.fFdr).sort((a, b) => a - b);

		const yLabels = teams.map((t) => {
			const tags = (t.inPro ? '★' : '') + (t.inCur ? '◆' : '');
			return tags ? `${t.tla} ${tags}` : t.tla;
		});

		const cellsData = [];

		function makeCell(
			xIdx,
			yIdx,
			dispVal,
			rawVal,
			rkVal,
			matchup,
			teamTla,
			gwLabel,
			isSummary,
			distArr
		) {
			const rounded = Math.round(dispVal);
			const pct = empiricalPercentile(dispVal, distArr);
			const t = isRanked || isQuantile ? pct : (dispVal - 1000) / 400;
			const rgb = interpolateViridisUnit(t);
			const bg = `rgb(${rgb[0]},${rgb[1]},${rgb[2]})`;
			const fg = contrastTextForRgb(rgb);
			return {
				value: [xIdx, yIdx, isRanked || isQuantile ? Math.round(pct * 100) : rounded],
				dispFdr: rounded,
				rawFdr: Math.round(rawVal),
				rkFdr: Math.round(rkVal),
				pctRank: Math.round(pct * 100),
				matchup,
				team: teamTla,
				gw: gwLabel,
				isSummary,
				itemStyle: {
					color: bg,
					borderColor: th.cellBorder,
					borderWidth: 2,
					borderRadius: 4
				},
				label: {
					color: fg
				}
			};
		}

		teams.forEach((team, yIdx) => {
			gwCols.forEach((g, xIdx) => {
				const c = team.cells.get(g.num);
				if (c) {
					const distArr = isRanked ? sortedByGw.get(g.num) || sortedSingle : sortedSingle;
					cellsData.push(
						makeCell(
							xIdx,
							yIdx,
							c.val,
							c.rawVal,
							c.rkVal,
							c.matchup,
							team.tla,
							g.gw,
							false,
							distArr
						)
					);
				}
			});
			cellsData.push(
				makeCell(
					gwCols.length,
					yIdx,
					team.wFdr,
					team.wRaw,
					team.wRk,
					'Weighted 5-GW',
					team.tla,
					'WTD 5GW',
					true,
					sortedWtd
				)
			);
			cellsData.push(
				makeCell(
					gwCols.length + 1,
					yIdx,
					team.fFdr,
					team.fRaw,
					team.fRk,
					'Flat 5-GW Avg',
					team.tla,
					'FLAT 5GW',
					true,
					sortedFlat
				)
			);
		});

		const subtext = isRanked
			? 'Solver 1:1 Per-GW Gaussian Rank N(1200, 90²): Yellow = Softest · Purple = Toughest · ★ Opt · ◆ Cur'
			: isQuantile
				? 'Raw FFS Values + 5-GW Window Quantile Viridis (p0–p100): Yellow = Softest · Purple = Toughest · ★ Opt · ◆ Cur'
				: 'Raw FFS Values + Symmetric Linear Viridis (1000–1400, Mid=1200): Yellow = 1000 · Purple = 1400 · ★ Opt · ◆ Cur';

		return {
			backgroundColor: 'transparent',
			animationDuration: 300,
			title: {
				text: title,
				subtext,
				left: 8,
				top: 4,
				textStyle: { color: th.title, fontSize: 14, fontWeight: 700 },
				subtextStyle: { color: th.subtext, fontSize: 10.5 }
			},
			grid: { left: 72, right: 20, top: 82, bottom: 44 },
			tooltip: {
				backgroundColor: th.tooltipBg,
				borderColor: th.tooltipBorder,
				borderWidth: 1,
				textStyle: { color: th.tooltipText, fontSize: 12 },
				formatter: (p) => {
					const d = p.data;
					const val = d.dispFdr;
					const zone =
						val > 1250
							? `<span style="color:${th.negative};font-weight:700">RED ZONE (&gt;1250)</span>`
							: val < 1140
								? `<span style="color:${th.positive};font-weight:700">SOFT TARGET (&lt;1140)</span>`
								: `<span style="color:${th.subtext}">NEUTRAL</span>`;
					return `
						<div>
							<strong style="font-size:13px">${d.team} — ${d.gw}</strong><br/>
							Opponent: <strong>${d.matchup}</strong><br/>
							Solver Ranked ${isAtt ? 'FDR_A' : 'FDR_D'}: <strong>${d.rkFdr}</strong> &nbsp;(<strong>p${d.pctRank}</strong>)<br/>
							Raw FFS ${isAtt ? 'FDR_A' : 'FDR_D'}: <strong>${d.rawFdr}</strong> &nbsp;· ${zone}
						</div>
					`;
				}
			},
			xAxis: {
				type: 'category',
				position: 'top',
				data: xLabels,
				axisLine: { show: false },
				axisTick: { show: false },
				axisLabel: { color: th.title, fontSize: 10.5, fontWeight: 700, lineHeight: 13 }
			},
			yAxis: {
				type: 'category',
				data: yLabels,
				axisLine: { show: false },
				axisTick: { show: false },
				axisLabel: {
					fontSize: 11,
					fontWeight: 700,
					color: (val) =>
						val.includes('★') ? th.starText : val.includes('◆') ? th.diamondText : th.label
				}
			},
			visualMap: {
				show: true,
				min: isRanked || isQuantile ? 0 : 1000,
				max: isRanked || isQuantile ? 100 : 1400,
				calculable: false,
				orient: 'horizontal',
				left: 'center',
				bottom: 4,
				itemHeight: 180,
				itemWidth: 10,
				text:
					isRanked || isQuantile
						? ['Hardest (p100)', 'Easiest (p0)']
						: ['1400 (Hardest)', '1000 (Easiest)'],
				textStyle: { color: th.subtext, fontSize: 10 },
				inRange: {
					color: VIRIDIS_R_RGB.map((rgb) => `rgb(${rgb[0]},${rgb[1]},${rgb[2]})`)
				}
			},
			series: [
				{
					type: 'heatmap',
					data: cellsData,
					label: {
						show: true,
						fontSize: 9.5,
						fontWeight: 700,
						lineHeight: 11.5,
						formatter: (p) => {
							const d = p.data;
							if (d.isSummary) return `${d.dispFdr}`;
							return `${d.matchup}\n${d.dispFdr}`;
						}
					}
				}
			]
		};
	}
</script>

<div class="rounded-xl border border-base-300 bg-base-200 p-3 shadow-sm">
	<QueryLoad {data} let:loaded>
		<ECharts
			data={loaded}
			config={buildOption(loaded, scaleMode, $chartTheme)}
			{height}
			renderer="svg"
		/>
	</QueryLoad>
</div>
