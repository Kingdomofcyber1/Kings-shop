import {defineConfig} from 'vite';import react from '@vitejs/plugin-react';
// en/ar entry pages carry <base href="../"> so ./data, ./icons resolve to
// the parent app root; Vite emits ../assets/... for them, which under that
// base would escape website/ entirely — rewrite to assets/... (base-relative).
const langEntryAssets={name:'ks-lang-entry-assets',transformIndexHtml:{order:'post' as const,handler(html:string,ctx:{path:string}){return /\/(en|ar)\/index\.html$/.test(ctx.path)?html.replaceAll('../assets/','assets/'):html}}};
export default defineConfig({plugins:[react(),langEntryAssets],base:'./',build:{sourcemap:false,chunkSizeWarningLimit:650,rollupOptions:{input:{index:'index.html',en:'en/index.html',ar:'ar/index.html'},output:{entryFileNames:'assets/index-[hash].js',chunkFileNames:'assets/index-[hash].js',assetFileNames:'assets/index-[hash][extname]'}}}});
