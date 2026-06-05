import axios from "axios";
const api = axios.create({ baseURL: "/api", timeout: 60000, headers: { "Content-Type": "application/json" } });
export default api;

export const forecast = (symbol) => api.post("/forecast", { symbol });
export const read = (symbol) => api.post("/read", { symbol });
export const getOrb = (symbol) => api.get(`/orb/${symbol}`);
export const scan = () => api.get("/scan");
export const getModel = () => api.get("/model");
