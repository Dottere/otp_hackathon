<script setup>
	import {computed, ref} from "vue";
	import {validateSpecFile} from "../services/wbsApi";

	const props = defineProps({
		loading: {
			type: Boolean,
			default: false,
		},
	});

	const emit = defineEmits(["submit"]);

	const projectTitle = ref("");
	const prompt = ref("");
	const domain = ref("banking");
	const selectedFile = ref(null);
	const fileError = ref("");
	const isDragging = ref(false);
	const fileInputRef = ref(null);

	const canSubmit = computed(() => {
		return (
			!props.loading &&
			(prompt.value.trim().length > 0 || selectedFile.value !== null)
		);
	});

	const fileBadge = computed(() => {
		if (!selectedFile.value) return "";
		return selectedFile.value.name.toLowerCase().endsWith(".pdf")
			? "PDF"
			: "MD";
	});

	function formatSize(bytes) {
		if (bytes < 1024) return `${bytes} B`;
		if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
		return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
	}

	function handleFile(file) {
		fileError.value = "";
		if (!file) return;
		const err = validateSpecFile(file);
		if (err) {
			fileError.value = err;
			selectedFile.value = null;
			return;
		}
		selectedFile.value = file;
	}

	function onFileChange(event) {
		const file = event.target.files?.[0];
		handleFile(file);
	}

	function onDrop(event) {
		isDragging.value = false;
		const file = event.dataTransfer?.files?.[0];
		handleFile(file);
	}

	function removeFile() {
		selectedFile.value = null;
		fileError.value = "";
		if (fileInputRef.value) {
			fileInputRef.value.value = "";
		}
	}

	function onSubmit() {
		if (!canSubmit.value) return;
		emit("submit", {
			projectTitle: projectTitle.value,
			prompt: prompt.value,
			file: selectedFile.value,
			domain: domain.value,
		});
	}
</script>

<template>
	<form class="space-y-5" @submit.prevent="onSubmit">
		<div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
			<div class="sm:col-span-2">
				<label
					for="project-title"
					class="block text-sm font-medium text-slate-300 mb-1.5"
				>
					Project Title
					<span class="text-slate-500 font-normal">(optional)</span>
				</label>
				<input
					id="project-title"
					v-model="projectTitle"
					type="text"
					placeholder="e.g. Instant SEPA Payment Microservice"
					class="w-full rounded-xl border border-slate-700 bg-slate-950/70 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
				/>
			</div>
		</div>

		<div>
			<label
				for="spec-prompt"
				class="block text-sm font-medium text-slate-300 mb-1.5"
			>
				Specification Prompt
			</label>
			<textarea
				id="spec-prompt"
				v-model="prompt"
				rows="6"
				placeholder="Describe the project requirements, architecture constraints, compliance needs, or paste a brief specification..."
				class="w-full rounded-xl border border-slate-700 bg-slate-950/70 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500 resize-y"
			/>
		</div>

		<div>
			<span class="block text-sm font-medium text-slate-300 mb-1.5">
				Attach Specification Document
				<span class="text-slate-500 font-normal"
					>(.md or .pdf — text extracted on backend)</span
				>
			</span>

			<div
				v-if="!selectedFile"
				role="button"
				tabindex="0"
				class="rounded-xl border-2 border-dashed p-6 text-center transition cursor-pointer"
				:class="
					isDragging
						? 'border-emerald-400 bg-emerald-500/10'
						: 'border-slate-700 bg-slate-950/40 hover:border-slate-500'
				"
				@click="fileInputRef?.click()"
				@keydown.enter.prevent="fileInputRef?.click()"
				@dragover.prevent="isDragging = true"
				@dragleave.prevent="isDragging = false"
				@drop.prevent="onDrop"
			>
				<input
					ref="fileInputRef"
					type="file"
					accept=".md,.markdown,.pdf,application/pdf,text/markdown"
					class="hidden"
					@change="onFileChange"
				/>
				<p class="text-sm text-slate-300 font-medium">
					Drop a <span class="text-emerald-400">.md</span> or
					<span class="text-emerald-400">.pdf</span> file here, or click to
					browse
				</p>
				<p class="text-xs text-slate-500 mt-1">
					Up to 10 MB • Stays on-premise, never sent to commercial AI APIs
				</p>
			</div>

			<div
				v-else
				class="flex items-center justify-between rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3"
			>
				<div class="flex items-center gap-3 min-w-0">
					<span
						class="shrink-0 rounded-md bg-emerald-500/20 px-2 py-0.5 text-xs font-bold text-emerald-300 border border-emerald-500/30"
					>
						{{ fileBadge }}
					</span>
					<div class="min-w-0">
						<p class="text-sm font-medium text-slate-100 truncate">
							{{ selectedFile.name }}
						</p>
						<p class="text-xs text-slate-400">
							{{ formatSize(selectedFile.size) }}
						</p>
					</div>
				</div>
				<button
					type="button"
					class="ml-3 shrink-0 rounded-lg px-2.5 py-1 text-xs font-medium text-slate-300 hover:bg-slate-800 hover:text-white transition cursor-pointer"
					@click="removeFile"
				>
					Remove
				</button>
			</div>

			<p v-if="fileError" class="mt-2 text-xs text-rose-400">
				{{ fileError }}
			</p>
		</div>

		<div class="flex items-center justify-between pt-2">
			<p class="text-xs text-slate-500">
				Provide a prompt, a document, or both.
			</p>
			<button
				type="submit"
				:disabled="!canSubmit"
				class="inline-flex items-center gap-2 rounded-xl px-5 py-2.5 text-sm font-semibold transition"
				:class="
					canSubmit
						? 'bg-emerald-500 hover:bg-emerald-400 text-slate-950 cursor-pointer'
						: 'bg-slate-800 text-slate-500 cursor-not-allowed'
				"
			>
				<span
					v-if="loading"
					class="inline-block h-4 w-4 animate-spin rounded-full border-2 border-slate-950 border-t-transparent"
				/>
				{{ loading ? "Decomposing WBS..." : "Generate WBS & Pre-Mortem" }}
			</button>
		</div>
	</form>
</template>
