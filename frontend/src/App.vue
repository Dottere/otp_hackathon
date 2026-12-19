<script setup>
import { ref } from 'vue'
import SpecInputForm from './components/SpecInputForm.vue'
import WbsResultView from './components/WbsResultView.vue'
import { submitWbsSpec } from './services/wbsApi'

const loading = ref(false)
const errorMessage = ref('')
const wbsResult = ref(null)

async function handleSubmit(payload) {
  loading.value = true
  errorMessage.value = ''
  try {
    wbsResult.value = await submitWbsSpec(payload)
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Failed to generate WBS.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="min-h-screen bg-slate-950 text-slate-100 py-10 px-4 sm:px-6">
    <div class="max-w-4xl mx-auto space-y-8">
      <header class="space-y-2">
        <div class="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-300">
          Layer 1 • AI WBS Decomposer + Pre-Mortem Critic
        </div>
        <h1 class="text-3xl sm:text-4xl font-bold tracking-tight text-white">
          EstiGraph <span class="text-emerald-400">AI</span>
        </h1>
        <p class="text-sm text-slate-400 max-w-2xl">
          Enter a specification prompt and/or attach a <code class="text-slate-200">.md</code> or
          <code class="text-slate-200">.pdf</code> specification. The Python backend extracts the
          document text and runs on-premise WBS decomposition + banking Pre-Mortem critique.
        </p>
      </header>

      <section class="rounded-2xl border border-slate-800 bg-slate-900/80 p-6 sm:p-8 shadow-xl">
        <SpecInputForm :loading="loading" @submit="handleSubmit" />

        <div
          v-if="errorMessage"
          class="mt-5 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-300"
        >
          {{ errorMessage }}
        </div>
      </section>

      <section
        v-if="wbsResult"
        class="rounded-2xl border border-slate-800 bg-slate-900/80 p-6 sm:p-8 shadow-xl"
      >
        <WbsResultView :result="wbsResult" />
      </section>
    </div>
  </main>
</template>
