<script setup>
import { ref } from 'vue'

const count = ref(0)
</script>

<template>
  <main class="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-6">
    <div class="max-w-md w-full rounded-2xl border border-slate-800 bg-slate-900 p-8 shadow-xl text-center space-y-4">
      <h1 class="text-3xl font-bold tracking-tight text-emerald-400">
        EstiGraph AI
      </h1>
      <p class="text-slate-400">
        Vue 3 + Vite + Tailwind CSS frontend is running in Docker.
      </p>
      <button
        type="button"
        class="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold transition cursor-pointer"
        @click="count++"
      >
        Count: {{ count }}
      </button>
    </div>
  </main>
</template>
