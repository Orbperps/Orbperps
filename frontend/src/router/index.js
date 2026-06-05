import { createRouter, createWebHistory } from "vue-router";
import OrbView from "@/views/OrbView.vue";
import Scan from "@/views/Scan.vue";

export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "Orb", component: OrbView },
    { path: "/scan", name: "Scan", component: Scan },
  ],
});
