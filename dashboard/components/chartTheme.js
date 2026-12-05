import { readable } from 'svelte/store';

export const VIRIDIS_HEX = ['#440154', '#414487', '#2A788E', '#22A884', '#7AD151', '#FDE725'];
export const VIRIDIS_R_RGB = [
	[253, 231, 37],
	[122, 209, 81],
	[34, 168, 132],
	[42, 120, 142],
	[65, 68, 135],
	[68, 1, 84]
];

export const LIGHT_PALETTE = {
	mode: 'light',
	title: '#0F172A',
	subtext: '#475569',
	label: '#1E293B',
	muted: '#64748B',
	axisLine: '#CBD5E1',
	gridLine: '#E2E8F0',
	tooltipBg: '#FFFFFF',
	tooltipBorder: '#CBD5E1',
	tooltipText: '#0F172A',
	tooltipDivider: '#E2E8F0',
	frontierLine: '#475569',
	pointBorder: '#334155',
	starBorder: '#B45309',
	starText: '#B45309',
	diamondBorder: '#0284C7',
	diamondText: '#0284C7',
	ownedText: '#0284C7',
	lockBarCur: '#10B981',
	lockBarOpt: '#059669',
	lockText: '#047857',
	upgradeBar: '#D97706',
	upgradeText: '#B45309',
	gapRed: '#DC2626',
	parityBlue: '#0284C7',
	positive: '#059669',
	negative: '#DC2626',
	indigo: '#4F46E5',
	gold: '#D97706',
	cyan: '#0891B2',
	orange: '#EA580C',
	purple: '#7C3AED',
	highlight: '#CA8A04',
	cellBorder: '#FFFFFF',
	forgeUnselectedBg: '#F1F5F9',
	forgeUnselectedFg: '#94A3B8',
	forgeBenchBg: '#2563EB',
	forgeBenchFg: '#FFFFFF',
	forgeAltBg: '#F59E0B',
	forgeAltFg: '#451A03',
	forgeLockBg: '#10B981',
	forgeLockFg: '#FFFFFF',
	clsColors: {
		IMMORTAL: '#059669',
		ROBUST: '#059669',
		HORIZON: '#0284C7',
		PUNT: '#7C3AED',
		FRINGE: '#D97706',
		UNSELECTED: '#64748B'
	},
	viridisRamp: VIRIDIS_HEX,
	fdrStops: [
		{ v: 1000, rgb: VIRIDIS_R_RGB[0] },
		{ v: 1080, rgb: VIRIDIS_R_RGB[1] },
		{ v: 1160, rgb: VIRIDIS_R_RGB[2] },
		{ v: 1240, rgb: VIRIDIS_R_RGB[3] },
		{ v: 1320, rgb: VIRIDIS_R_RGB[4] },
		{ v: 1400, rgb: VIRIDIS_R_RGB[5] }
	]
};

export const DARK_PALETTE = {
	mode: 'dark',
	title: '#F8FAFC',
	subtext: '#94A3B8',
	label: '#E2E8F0',
	muted: '#94A3B8',
	axisLine: '#334155',
	gridLine: '#1E293B',
	tooltipBg: '#0F172A',
	tooltipBorder: '#334155',
	tooltipText: '#F1F5F9',
	tooltipDivider: '#1E293B',
	frontierLine: '#94A3B8',
	pointBorder: '#0F172A',
	starBorder: '#FBBF24',
	starText: '#FBBF24',
	diamondBorder: '#38BDF8',
	diamondText: '#38BDF8',
	ownedText: '#38BDF8',
	lockBarCur: '#10B981',
	lockBarOpt: '#059669',
	lockText: '#34D399',
	upgradeBar: '#F59E0B',
	upgradeText: '#FBBF24',
	gapRed: '#EF4444',
	parityBlue: '#38BDF8',
	positive: '#10B981',
	negative: '#EF4444',
	indigo: '#6366F1',
	gold: '#FBBF24',
	cyan: '#06B6D4',
	orange: '#FB923C',
	purple: '#A855F7',
	highlight: '#FDE047',
	cellBorder: '#0B1120',
	forgeUnselectedBg: '#1E293B',
	forgeUnselectedFg: '#64748B',
	forgeBenchBg: '#3B82F6',
	forgeBenchFg: '#F8FAFC',
	forgeAltBg: '#F59E0B',
	forgeAltFg: '#451A03',
	forgeLockBg: '#10B981',
	forgeLockFg: '#052E16',
	clsColors: {
		IMMORTAL: '#10B981',
		ROBUST: '#10B981',
		HORIZON: '#38BDF8',
		PUNT: '#C084FC',
		FRINGE: '#F59E0B',
		UNSELECTED: '#64748B'
	},
	viridisRamp: VIRIDIS_HEX,
	fdrStops: [
		{ v: 1000, rgb: VIRIDIS_R_RGB[0] },
		{ v: 1080, rgb: VIRIDIS_R_RGB[1] },
		{ v: 1160, rgb: VIRIDIS_R_RGB[2] },
		{ v: 1240, rgb: VIRIDIS_R_RGB[3] },
		{ v: 1320, rgb: VIRIDIS_R_RGB[4] },
		{ v: 1400, rgb: VIRIDIS_R_RGB[5] }
	]
};

export function interpolateViridisUnit(t) {
	const clamped = Math.max(0, Math.min(1, t));
	const scaled = clamped * (VIRIDIS_R_RGB.length - 1);
	const lo = Math.floor(scaled);
	const hi = Math.min(VIRIDIS_R_RGB.length - 1, lo + 1);
	const frac = scaled - lo;
	const a = VIRIDIS_R_RGB[lo];
	const b = VIRIDIS_R_RGB[hi];
	return [
		Math.round(a[0] + frac * (b[0] - a[0])),
		Math.round(a[1] + frac * (b[1] - a[1])),
		Math.round(a[2] + frac * (b[2] - a[2]))
	];
}

export function interpolateFdrColor(val, stops) {
	if (val <= stops[0].v) return stops[0].rgb;
	if (val >= stops[stops.length - 1].v) return stops[stops.length - 1].rgb;
	for (let i = 0; i < stops.length - 1; i++) {
		const a = stops[i];
		const b = stops[i + 1];
		if (val >= a.v && val <= b.v) {
			const t = (val - a.v) / Math.max(1e-6, b.v - a.v);
			return [
				Math.round(a.rgb[0] + t * (b.rgb[0] - a.rgb[0])),
				Math.round(a.rgb[1] + t * (b.rgb[1] - a.rgb[1])),
				Math.round(a.rgb[2] + t * (b.rgb[2] - a.rgb[2]))
			];
		}
	}
	return stops[2].rgb;
}

export function contrastTextForRgb(rgb) {
	const lum = (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255;
	return lum > 0.54 ? '#0F172A' : '#F8FAFC';
}

function readDomPalette() {
	if (typeof document === 'undefined') return LIGHT_PALETTE;
	const attr = document.documentElement.getAttribute('data-theme');
	return attr === 'dark' ? DARK_PALETTE : LIGHT_PALETTE;
}

export const chartTheme = readable(LIGHT_PALETTE, (set) => {
	if (typeof document === 'undefined') return () => {};
	set(readDomPalette());
	const observer = new MutationObserver(() => set(readDomPalette()));
	observer.observe(document.documentElement, {
		attributes: true,
		attributeFilter: ['data-theme']
	});
	return () => observer.disconnect();
});
