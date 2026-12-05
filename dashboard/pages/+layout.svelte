<script>
	import '@evidence-dev/tailwind/fonts.css';
	import '../app.css';
	import { EvidenceDefaultLayout } from '@evidence-dev/core-components';
	export let data;
</script>

<EvidenceDefaultLayout
	{data}
	title="BAMF Dominator"
	homePageName="Command & Prophecy"
	fullWidth={true}
	maxWidth="1480px"
	githubRepo="https://github.com/ianchanning/fpl-dominator"
	builtWithEvidence={false}
	hideTOC={true}
	logo="/bamf_rainbow.svg"
>
	<slot slot="content" />
</EvidenceDefaultLayout>
