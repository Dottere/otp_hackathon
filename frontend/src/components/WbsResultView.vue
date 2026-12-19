<script setup>
	defineProps({
		result: {
			type: Object,
			required: true,
		},
	});

	function complexityClass(level) {
		switch (level) {
			case "low":
				return "bg-sky-500/15 text-sky-300 border-sky-500/30";
			case "medium":
				return "bg-amber-500/15 text-amber-300 border-amber-500/30";
			case "high":
				return "bg-orange-500/15 text-orange-300 border-orange-500/30";
			case "very_high":
				return "bg-rose-500/15 text-rose-300 border-rose-500/30";
			default:
				return "bg-slate-800 text-slate-300 border-slate-700";
		}
	}
</script>

<template>
	<section class="space-y-6">
		<div class="flex flex-wrap items-center justify-between gap-3">
			<div>
				<h2 class="text-xl font-bold text-slate-100">
					{{ result.project_title || "Generated Work Breakdown Structure" }}
				</h2>
				<p class="text-xs text-slate-400 mt-0.5">
					{{ result.tasks?.length || 0 }} tasks •
					{{ result.critic_findings?.length || 0 }} Pre-Mortem findings •
					{{ result.clarifying_questions?.length || 0 }} clarifying questions
				</p>
			</div>
		</div>

		<div v-if="result.tasks?.length" class="space-y-3">
			<h3 class="text-sm font-semibold uppercase tracking-wider text-slate-400">
				Role-Aware WBS Tasks
			</h3>
			<div class="grid gap-3">
				<article
					v-for="task in result.tasks"
					:key="task.id"
					class="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2"
				>
					<div class="flex flex-wrap items-center justify-between gap-2">
						<div class="flex items-center gap-2 min-w-0">
							<span class="font-mono text-xs text-emerald-400">{{
								task.id
							}}</span>
							<h4 class="text-sm font-semibold text-slate-100">
								{{ task.title }}
							</h4>
						</div>
						<div class="flex flex-wrap items-center gap-1.5">
							<span
								class="rounded-md border border-slate-700 bg-slate-800 px-2 py-0.5 text-xs font-medium text-slate-200"
							>
								{{ task.role }}
							</span>
							<span
								v-if="task.complexity"
								class="rounded-md border px-2 py-0.5 text-xs font-medium"
								:class="complexityClass(task.complexity)"
							>
								{{ task.complexity }}
							</span>
							<span
								v-if="task.source === 'critic'"
								class="rounded-md border border-amber-500/40 bg-amber-500/15 px-2 py-0.5 text-xs font-semibold text-amber-300"
							>
								Pre-Mortem Added
							</span>
						</div>
					</div>

					<p class="text-xs text-slate-400 leading-relaxed">
						{{ task.description }}
					</p>

					<div
						v-if="task.dependencies?.length"
						class="flex items-center gap-1.5 text-xs text-slate-500"
					>
						<span>Depends on:</span>
						<span
							v-for="dep in task.dependencies"
							:key="dep"
							class="font-mono rounded bg-slate-900 border border-slate-800 px-1.5 py-0.5 text-slate-300"
						>
							{{ dep }}
						</span>
					</div>
				</article>
			</div>
		</div>

		<div v-if="result.critic_findings?.length" class="space-y-3">
			<h3 class="text-sm font-semibold uppercase tracking-wider text-amber-400">
				Pre-Mortem Critic Audit
			</h3>
			<div class="grid gap-2.5">
				<div
					v-for="(finding, idx) in result.critic_findings"
					:key="idx"
					class="rounded-xl border border-amber-500/30 bg-amber-500/5 p-3.5 text-xs space-y-1"
				>
					<div class="flex items-center gap-2">
						<span class="font-semibold uppercase text-amber-300">{{
							finding.category
						}}</span>
						<span v-if="finding.severity" class="text-slate-400"
							>• {{ finding.severity }}</span
						>
					</div>
					<p class="text-slate-300">{{ finding.description }}</p>
				</div>
			</div>
		</div>

		<div v-if="result.clarifying_questions?.length" class="space-y-3">
			<h3 class="text-sm font-semibold uppercase tracking-wider text-sky-400">
				High-Impact Clarifying Questions (VoI)
			</h3>
			<ul class="space-y-2">
				<li
					v-for="q in result.clarifying_questions"
					:key="q.id"
					class="rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-3 text-xs text-slate-300"
				>
					{{ q.question }}
				</li>
			</ul>
		</div>
	</section>
</template>
