import React from 'react';import{createRoot}from'react-dom/client';import App from'./App';import'./styles/app.css';
// Set the saved language direction before React paints, so an English
// visitor never sees an RTL first frame (and vice versa).
try{const urlLang=new URLSearchParams(location.search).get('lang');const savedLang=urlLang==='en'||urlLang==='ar'?urlLang:localStorage.getItem('ks-lang')==='en'?'en':'ar';const savedTheme=localStorage.getItem('ks-theme')==='dark'?'dark':'light';const el=document.documentElement;el.lang=savedLang;el.dir=savedLang==='ar'?'rtl':'ltr';el.dataset.theme=savedTheme;el.style.colorScheme=savedTheme;el.style.background=savedTheme==='dark'?'#0d0f12':'#f6f7f9'}catch{}
createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>);if('serviceWorker'in navigator&&location.protocol.startsWith('http'))addEventListener('load',()=>navigator.serviceWorker.register('./sw.js').catch(()=>{}));
