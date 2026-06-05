<template>
  <div class="orb-view">
    <div class="page-header">
      <div>
        <h1>The Orb</h1>
        <p class="sub">The liquidation terrain — and where the cascade ignites.</p>
      </div>
      <div class="controls">
        <select v-model="symbol" class="inp">
          <option v-for="s in markets" :key="s" :value="s">{{ s }}</option>
        </select>
        <button class="btn btn-accent" @click="run" :disabled="loading">{{ loading ? "Scanning..." : "Forecast" }}</button>
        <button class="btn" @click="askAgent" :disabled="reading || !fc">{{ reading ? "Reading..." : "Agent read" }}</button>
      </div>
    </div>

    <div v-if="fc" class="result">
      <!-- cascade summary -->
      <div class="cascade" :class="fc.direction">
        <div class="cas-main">
          <div class="cas-prob">
            <span class="cp-num" :class="probClass(fc.cascade_probability)">{{ (fc.cascade_probability*100).toFixed(0) }}%</span>
            <span class="cp-label">cascade probability</span>
          </div>
          <div class="cas-dir" :class="fc.direction">
            <span class="cd-arrow">{{ fc.direction === 'down' ? '▼' : fc.direction === 'up' ? '▲' : '◆' }}</span>
            <span>{{ fc.direction === 'down' ? 'long flush' : fc.direction === 'up' ? 'short squeeze' : 'balanced' }}</span>
          </div>
        </div>
        <div class="cas-stats">
          <div class="cs"><span class="csl">Trigger distance</span><span class="csv">{{ fc.trigger_distance_pct.toFixed(1) }}%</span></div>
          <div class="cs"><span class="csl">Expected magnitude</span><span class="csv accent">{{ fc.expected_magnitude_pct.toFixed(1) }}%</span></div>
          <div class="cs"><span class="csl">Pressure</span><span class="csv">{{ (fc.pressure*100).toFixed(0) }}%</span></div>
          <div class="cs"><span class="csl">Device</span><span class="csv dev">{{ fc.device }}</span></div>
        </div>
      </div>

      <!-- liquidation map -->
      <div class="map-block" v-if="orb">
        <div class="mb-title">Liquidation map <span class="mb-hint">walls by distance from price</span></div>
        <!-- shorts above -->
        <div class="walls shorts">
          <div v-for="(w, i) in shortWalls" :key="'s'+i" class="wall-row">
            <span class="wr-label up">short +{{ w.distance_pct.toFixed(1) }}%</span>
            <div class="wr-bar"><div class="wr-fill up" :style="{ width: (w.density / maxDensity * 100) + '%' }"></div></div>
            <span class="wr-den">{{ (w.density*100).toFixed(0) }}%</span>
          </div>
        </div>
        <!-- price line -->
        <div class="price-line"><span>price ◎{{ fc && orb.price.toLocaleString() }}</span></div>
        <!-- longs below -->
        <div class="walls longs">
          <div v-for="(w, i) in longWalls" :key="'l'+i" class="wall-row">
            <span class="wr-label down">long −{{ w.distance_pct.toFixed(1) }}%</span>
            <div class="wr-bar"><div class="wr-fill down" :style="{ width: (w.density / maxDensity * 100) + '%' }"></div></div>
            <span class="wr-den">{{ (w.density*100).toFixed(0) }}%</span>
          </div>
        </div>
      </div>

      <!-- agent read -->
      <div v-if="agentRead" class="agent">
        <div class="ag-head">
          <span class="ag-stance">{{ agentRead.stance }}</span>
          <span class="ag-urgency" :class="agentRead.urgency">{{ agentRead.urgency }}</span>
        </div>
        <div class="ag-read">{{ agentRead.read }}</div>
        <div class="ag-trigger">⚡ {{ agentRead.trigger }}</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from "vue";
import { forecast, getOrb, read } from "@/api/index.js";

const markets = ["SOL-PERP", "BTC-PERP", "ETH-PERP", "WIF-PERP", "BONK-PERP", "JUP-PERP", "JTO-PERP"];
const symbol = ref("SOL-PERP");
const loading = ref(false), reading = ref(false);
const fc = ref(null), orb = ref(null), agentRead = ref(null);

const probClass = (p) => p >= 0.6 ? "down" : p >= 0.35 ? "warn" : "up";
const longWalls = computed(() => orb.value ? [...orb.value.long_walls].sort((a,b)=>a.distance_pct-b.distance_pct).slice(0,8) : []);
const shortWalls = computed(() => orb.value ? [...orb.value.short_walls].sort((a,b)=>b.distance_pct-a.distance_pct).slice(0,8) : []);
const maxDensity = computed(() => {
  const all = [...longWalls.value, ...shortWalls.value].map(w => w.density);
  return all.length ? Math.max(...all) : 1;
});

async function run() {
  loading.value = true; agentRead.value = null;
  try {
    fc.value = (await forecast(symbol.value)).data;
    orb.value = (await getOrb(symbol.value)).data;
  } catch { fc.value = null; orb.value = null; }
  finally { loading.value = false; }
}
async function askAgent() {
  reading.value = true;
  try { agentRead.value = (await read(symbol.value)).data.read; }
  catch {} finally { reading.value = false; }
}
</script>

<style scoped>
.orb-view { display: flex; flex-direction: column; gap: 20px; }
.page-header { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 12px; }
.page-header h1 { font-size: 18px; color: var(--accent); }
.sub { font-size: 11px; color: var(--muted); margin-top: 2px; }
.controls { display: flex; gap: 8px; }
.inp { background: var(--surface); border: 1px solid var(--border); color: var(--text); font-family: var(--font); font-size: 12px; padding: 8px 12px; border-radius: 6px; }
.btn { background: var(--surface); border: 1px solid var(--border); color: var(--muted); padding: 8px 16px; border-radius: 6px; cursor: pointer; font-family: var(--font); font-size: 12px; }
.btn:hover { border-color: var(--accent); color: var(--accent); }
.btn:disabled { opacity: 0.4; cursor: not-allowed; }
.btn-accent { background: var(--accent); border-color: var(--accent); color: #000; font-weight: 700; }
.result { display: flex; flex-direction: column; gap: 16px; }
.cascade { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 18px; display: flex; flex-direction: column; gap: 14px; }
.cascade.down { border-left: 3px solid var(--down); }
.cascade.up { border-left: 3px solid var(--up); }
.cascade.balanced { border-left: 3px solid var(--muted); }
.cas-main { display: flex; align-items: center; gap: 28px; }
.cas-prob { display: flex; flex-direction: column; }
.cp-num { font-size: 38px; font-weight: 700; line-height: 1; }
.cp-num.down { color: var(--down); } .cp-num.warn { color: var(--warn); } .cp-num.up { color: var(--up); }
.cp-label { font-size: 11px; color: var(--muted); text-transform: uppercase; margin-top: 4px; }
.cas-dir { display: flex; align-items: center; gap: 8px; font-size: 14px; padding: 6px 14px; border-radius: 6px; }
.cas-dir.down { background: rgba(244,63,94,0.1); color: var(--down); }
.cas-dir.up { background: rgba(52,211,153,0.1); color: var(--up); }
.cas-dir.balanced { background: var(--border); color: var(--muted); }
.cd-arrow { font-size: 16px; }
.cas-stats { display: flex; gap: 28px; flex-wrap: wrap; border-top: 1px solid var(--border); padding-top: 12px; }
.cs { display: flex; flex-direction: column; gap: 2px; }
.csl { font-size: 10px; color: var(--muted); text-transform: uppercase; }
.csv { font-size: 14px; }
.csv.accent { color: var(--accent); }
.csv.dev { color: var(--accent2); text-transform: uppercase; font-size: 11px; }
.map-block { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 18px; }
.mb-title { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 14px; }
.mb-hint { text-transform: none; opacity: 0.7; }
.walls { display: flex; flex-direction: column; gap: 4px; }
.wall-row { display: flex; align-items: center; gap: 10px; font-size: 11px; }
.wr-label { min-width: 110px; }
.wr-label.up { color: var(--up); } .wr-label.down { color: var(--down); }
.wr-bar { flex: 1; height: 12px; background: var(--border); border-radius: 3px; overflow: hidden; display: flex; }
.wr-fill { height: 100%; }
.wr-fill.up { background: var(--up); } .wr-fill.down { background: var(--down); }
.shorts .wr-bar { justify-content: flex-start; }
.wr-den { min-width: 36px; text-align: right; color: var(--muted); }
.price-line { text-align: center; font-size: 12px; color: var(--accent); border-top: 1px dashed var(--accent); border-bottom: 1px dashed var(--accent); padding: 6px 0; margin: 10px 0; }
.agent { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 16px; display: flex; flex-direction: column; gap: 8px; }
.ag-head { display: flex; align-items: center; gap: 12px; }
.ag-stance { font-weight: 700; font-size: 14px; color: var(--accent); }
.ag-urgency { font-size: 10px; padding: 1px 8px; border-radius: 3px; text-transform: uppercase; }
.ag-urgency.imminent { background: rgba(244,63,94,0.12); color: var(--down); }
.ag-urgency.elevated { background: rgba(251,191,36,0.12); color: var(--warn); }
.ag-urgency.latent, .ag-urgency.low { background: var(--border); color: var(--muted); }
.ag-read { font-size: 13px; line-height: 1.7; }
.ag-trigger { font-size: 11px; color: var(--warn); }
</style>
