<template>
  <div class="app-shell">
    <header class="topbar">
      <strong>RAGFlow Skill Orchestrator</strong>
      <nav>
        <RouterLink to="/pipelines">Pipelines</RouterLink>
        <RouterLink to="/runs">Runs</RouterLink>
      </nav>
    </header>
    <main class="page">
      <RouterView />
    </main>
  </div>
</template>

<script setup lang="ts">
</script>
