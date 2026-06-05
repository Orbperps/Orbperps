<template>
  <div id="orbperps">
    <nav class="navbar">
      <div class="brand">
        <span class="logo">🔮</span>
        <span class="brand-name">Orbperps</span>
        <span class="brand-sub">Liquidation Cascade · Solana</span>
      </div>
      <div class="nav-links">
        <router-link to="/">Orb</router-link>
        <router-link to="/scan">Scan</router-link>
      </div>
      <div class="status">
        <span class="dev" v-if="device">{{ device }}</span>
        <span class="dot" :class="online ? 'ok' : 'err'"></span>
        <span>{{ online ? "Engine live" : "Offline" }}</span>
      </div>
    </nav>
    <main class="main"><router-view /></main>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import axios from "axios";
const online = ref(false), device = ref("");
onMounted(async () => {
  try { const r = await axios.get("/health"); online.value = true; device.value = r.data.device || ""; }
  catch { online.value = false; }
});
</script>

<style>
:root {
  --bg: #060810;
  --surface: #0d1018;
  --border: #181d2b;
  --accent: #7c6cff;
  --accent2: #38bdf8;
  --down: #f43f5e;
  --up: #34d399;
  --warn: #fbbf24;
  --text: #e7e9f5;
  --muted: #4d5266;
  --font: "JetBrains Mono", "Cascadia Code", monospace;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body { background: var(--bg); color: var(--text); font-family: var(--font); font-size: 13px; line-height: 1.6; }
#orbperps { min-height: 100vh; display: flex; flex-direction: column; }
.navbar { display: flex; align-items: center; gap: 24px; padding: 12px 24px; background: var(--surface); border-bottom: 1px solid var(--border); position: sticky; top: 0; z-index: 100; }
.brand { display: flex; align-items: center; gap: 8px; }
.logo { font-size: 16px; }
.brand-name { font-size: 16px; font-weight: 700; color: var(--accent); }
.brand-sub { font-size: 11px; color: var(--muted); border-left: 1px solid var(--border); padding-left: 10px; }
.nav-links { display: flex; gap: 16px; margin-left: auto; }
.nav-links a { color: var(--muted); text-decoration: none; font-size: 12px; transition: color 0.2s; }
.nav-links a:hover, .nav-links a.router-link-active { color: var(--accent); }
.status { display: flex; align-items: center; gap: 8px; font-size: 11px; color: var(--muted); }
.dev { background: rgba(124,108,255,0.14); color: var(--accent); padding: 1px 7px; border-radius: 4px; text-transform: uppercase; font-size: 10px; }
.dot { width: 7px; height: 7px; border-radius: 50%; }
.dot.ok { background: var(--up); }
.dot.err { background: var(--down); }
.main { flex: 1; padding: 24px; max-width: 1400px; width: 100%; margin: 0 auto; }
</style>
