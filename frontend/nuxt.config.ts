export default defineNuxtConfig({
  compatibilityDate: '2025-06-01',
  devtools: { enabled: false },

  // SPA mode: the app talks to a local API and stores chats in localStorage.
  ssr: false,

  modules: ['@nuxtjs/tailwindcss'],

  css: ['~/assets/css/main.css', 'highlight.js/styles/github-dark.css'],

  runtimeConfig: {
    public: {
      // Empty = same origin. API calls hit /api/* on port 3000 and the
      // dev server proxies them to the backend below.
      apiBase: '',
    },
  },

  nitro: {
    devProxy: {
      '/api': {
        target: 'http://localhost:8000/api',
        changeOrigin: true,
      },
    },
  },

  app: {
    head: {
      title: 'ArcChat',
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'description', content: 'Local AI chat running on your own GPU' },
        { name: 'theme-color', content: '#09090b' },
      ],
      link: [
        {
          rel: 'icon',
          href:
            'data:image/svg+xml,' +
            encodeURIComponent(
              '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%230ea5e9"><path d="M13 2 4.1 12.7c-.4.5-.1 1.3.6 1.3H11l-1.8 7.2c-.2.8.8 1.3 1.3.6L19.9 11c.4-.5.1-1.3-.6-1.3H13l1.8-7.1c.2-.8-.8-1.3-1.3-.6Z"/></svg>'
            ),
        },
        { rel: 'preconnect', href: 'https://fonts.googleapis.com' },
        { rel: 'preconnect', href: 'https://fonts.gstatic.com', crossorigin: '' },
        {
          rel: 'stylesheet',
          href: 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap',
        },
      ],
    },
  },
})