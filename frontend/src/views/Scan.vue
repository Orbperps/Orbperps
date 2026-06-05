<template>
  <div class="scan-view">
    <div class="page-header">
      <div>
        <h1>Cascade Scan</h1>
        <p class="sub">Every market ranked by liquidation pressure.</p>
      </div>
      <button class="btn" @click="load" :disabled="loading">{{ loading ? "Scanning..." : "Rescan" }}</button>
    </div>
    <div v-if="rows.length === 0" class="empty">No forecasts.</div>
    <div class="scan-list">
      <div v-for="r in rows" :key="r.symbol" class="scan-row" :class="r.direction">
        <span class="sr-sym">{{ r.symbol }}</span>
        <span class="sr-dir" :class="r.direction">{{ r.direction === 'down' ? '▼ flush' : r.direction === 'up' ? '▲ squeeze' : '◆ bal' }}</span>
        <div class="sr-metric">
          <span class="sl">cascade</span>
          <div class="sbar"><div class="sfill" :class="probClass(r.cascade_probability)" :style="{ width: (r.cascade_probability*100)+'%' }"></div></div>
          <span class="sv">{{ (r.cascade_probability*100).toFixed(0) }}%</span>
        </div>
        <span class="sr-trig">trigger {{ r.trigger_distance_pct.toFixed(1) }}%</span>
        <span class="sr-mag accent">mag {{ r.expected_magnitude_pct.toFixed(1) }}%</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { scan } from "@/api/index.js";

const rows = ref([]), loading = ref(false);
const probClass = (p) => p >= 0.6 ? "down" : p >= 0.35 ? "warn" : "up";
async function load() {
  loading.value = true;
  try { rows.value = (await scan()).data.forecasts; }
  catch {} finally { loading.value = false; }
}
onMounted(load);
</script>

<style scoped>
.scan-view { display: flex; flex-direction: column; gap: 16px; }
.page-header { display: flex; justify-content: space-between; align-items: flex-start; }
.page-header h1 { font-size: 18px; color: var(--accent); }
.sub { font-size: 11px; color: var(--muted); margin-top: 2px; }
.btn { background: var(--surface); border: 1px solid var(--border); color: var(--muted); padding: 7px 14px; border-radius: 6px; cursor: pointer; font-family: var(--font); font-size: 12px; }
.empty { color: var(--muted); text-align: center; padding: 60px 0; }
.scan-list { display: flex; flex-direction: column; gap: 8px; }
.scan-row { display: flex; align-items: center; gap: 16px; background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 10px 14px; }
.scan-row.down { border-left: 3px solid var(--down); }
.scan-row.up { border-left: 3px solid var(--up); }
.scan-row.balanced { border-left: 3px solid var(--muted); }
.sr-sym { min-width: 100px; font-weight: 700; font-size: 13px; }
.sr-dir { min-width: 80px; font-size: 11px; }
.sr-dir.down { color: var(--down); } .sr-dir.up { color: var(--up); } .sr-dir.balanced { color: var(--muted); }
.sr-metric { flex: 1; display: flex; align-items: center; gap: 8px; }
.sl { font-size: 10px; color: var(--muted); text-transform: uppercase; min-width: 56px; }
.sbar { flex: 1; height: 6px; background: var(--border); border-radius: 3px; overflow: hidden; }
.sfill { height: 100%; }
.sfill.down { background: var(--down); } .sfill.warn { background: var(--warn); } .sfill.up { background: var(--up); }
.sv { font-size: 11px; min-width: 36px; text-align: right; }
.sr-trig { min-width: 100px; color: var(--muted); }
.sr-mag { min-width: 80px; }
.accent { color: var(--accent); }
</style>
