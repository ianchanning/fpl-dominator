<script>
	import { ECharts, QueryLoad } from '@evidence-dev/core-components';
	import { chartTheme } from './chartTheme.js';

	export let data;
	export let title = 'Scenario Forge Temporal Stability Matrix';
	export let height = '540px';

	function stateStyle(code, th) {
		if (code === 3) return { bg: th.forgeLockBg, fg: th.forgeLockFg, desc: 'Unanimous Starter [X]' };
		if (code === 2) return { bg: th.forgeAltBg, fg: th.forgeAltFg, desc: 'Altered Starter [X]*' };
		if (code === 1) return { bg: th.forgeBenchBg, fg: th.forgeBenchFg, desc: 'Bench [b]' };
		return { bg: th.forgeUnselectedBg, fg: th.forgeUnselectedFg, desc: 'Unselected .' };
	}

	function buildOption(rows, th) {
		const arr = Array.isArray(rows) ? rows : Array.from(rows || []);
		if (arr.length === 0) {
			return {
				title: {
					text: title,
					subtext: 'No scenario_forge.md found for this gameweek (run `bamf forge` to generate)',
					left: 10,
					top: 8,
					textStyle: { color: th.title, fontSize: 14 },
					subtextStyle: { color: th.subtext, fontSize: 11 }
				}
			};
		}

		const scMap = new Map();
		for (const r of arr) {
			const ord = Number(r.scenario_order) || 0;
			if (!scMap.has(r.scenario_name)) {
				scMap.set(r.scenario_name, ord);
			}
		}
		const scenarios = [...scMap.entries()]
			.sort((a, b) => a[1] - b[1])
			.map((e) => e[0]);

		const playerMap = new Map();
		for (const r of arr) {
			const pKey = `${r.surname}|${r.position}|${r.team_tla}`;
			if (!playerMap.has(pKey)) {
				playerMap.set(pKey, {
					key: pKey,
					surname: r.surname,
					position: r.position,
					team_tla: r.team_tla,
					price: Number(r.price) || 0,
					robustness_pct: Number(r.robustness_pct) || 0,
					classification: r.classification,
					class_order: Number(r.class_order) ?? 9,
					is_owned: r.is_owned === true || r.is_owned === 'True',
					cells: new Map()
				});
			}
			playerMap.get(pKey).cells.set(r.scenario_name, {
				badge: r.cell_badge,
				code: Number(r.state_code) || 0
			});
		}

		const players = [...playerMap.values()]
			.sort(
				(a, b) =>
					a.class_order - b.class_order ||
					b.robustness_pct - a.robustness_pct ||
					b.price - a.price
			)
			.reverse();

		const yLabels = players.map(
			(p) => `${p.is_owned ? '★ ' : ''}${p.surname} (${p.position}, ${p.team_tla})`
		);
		const rightLabels = players.map((p) => `${p.robustness_pct}%  ${p.classification}`);

		const cellsData = [];
		players.forEach((p, yIdx) => {
			scenarios.forEach((sc, xIdx) => {
				const cell = p.cells.get(sc) || { badge: '.', code: 0 };
				const style = stateStyle(cell.code, th);
				cellsData.push({
					value: [xIdx, yIdx, cell.code],
					badge: cell.badge,
					player: p,
					scenario: sc,
					itemStyle: {
						color: style.bg,
						borderColor: th.cellBorder,
						borderWidth: 3,
						borderRadius: 6
					},
					label: {
						color: style.fg
					}
				});
			});
		});

		return {
			backgroundColor: 'transparent',
			animationDuration: 300,
			title: {
				text: title,
				subtext: '★ = Currently Owned · [X] Unanimous Starter · [X]* Altered · [b] Bench · . Unselected',
				left: 8,
				top: 4,
				textStyle: { color: th.title, fontSize: 15, fontWeight: 700 },
				subtextStyle: { color: th.subtext, fontSize: 11 }
			},
			grid: { left: 200, right: 130, top: 72, bottom: 24 },
			tooltip: {
				backgroundColor: th.tooltipBg,
				borderColor: th.tooltipBorder,
				borderWidth: 1,
				textStyle: { color: th.tooltipText, fontSize: 12 },
				formatter: (params) => {
					const d = params.data;
					const p = d.player;
					const st = stateStyle(d.value[2], th);
					return `
						<div>
							<strong style="font-size:13px">${p.surname}</strong> (${p.team_tla} · ${p.position} · £${p.price.toFixed(1)}m)<br/>
							Scenario: <strong>${d.scenario}</strong> → <strong>${st.desc}</strong><br/>
							Robustness: <strong>${p.robustness_pct}%</strong> · Class: <strong style="color:${th.clsColors[p.classification] || th.label}">${p.classification}</strong>
						</div>
					`;
				}
			},
			xAxis: {
				type: 'category',
				position: 'top',
				data: scenarios,
				axisLine: { show: false },
				axisTick: { show: false },
				axisLabel: { color: th.title, fontSize: 11, fontWeight: 700 }
			},
			yAxis: [
				{
					type: 'category',
					data: yLabels,
					axisLine: { show: false },
					axisTick: { show: false },
					axisLabel: {
						fontSize: 11,
						fontWeight: 600,
						color: (val) => (val.startsWith('★') ? th.ownedText : th.label)
					}
				},
				{
					type: 'category',
					position: 'right',
					data: rightLabels,
					axisLine: { show: false },
					axisTick: { show: false },
					axisLabel: {
						fontSize: 10.5,
						fontWeight: 700,
						color: (val) => {
							for (const [k, col] of Object.entries(th.clsColors)) {
								if (val.includes(k)) return col;
							}
							return th.muted;
						}
					}
				}
			],
			visualMap: {
				show: false,
				min: 0,
				max: 3,
				inRange: {
					color: [th.forgeUnselectedBg, th.forgeBenchBg, th.forgeAltBg, th.forgeLockBg]
				}
			},
			series: [
				{
					type: 'heatmap',
					data: cellsData,
					label: {
						show: true,
						fontSize: 11,
						fontWeight: 800,
						formatter: (p) => p.data.badge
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
