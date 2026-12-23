import type { Config } from "tailwindcss";
const config: Config = {content:["./src/**/*.{js,ts,jsx,tsx,mdx}"],theme:{extend:{colors:{ink:"#17191d",muted:"#777d87",canvas:"#f5f5f7"},boxShadow:{soft:"0 8px 30px rgba(20,25,35,.05)"}}},plugins:[]};
export default config;
