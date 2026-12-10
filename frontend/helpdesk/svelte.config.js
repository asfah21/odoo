import adapter from '@sveltejs/adapter-static';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';

// Default production path is https://odoo.db-ku.com/ui/ticket
// Set BASE_PATH= (empty) only if the app is served at the domain root.
const base = process.env.BASE_PATH ?? '/ui/ticket';

/** @type {import('@sveltejs/kit').Config} */
const config = {
    preprocess: vitePreprocess(),
    kit: {
        paths: { base },
        adapter: adapter({
            fallback: 'index.html',
            precompress: false,
            strict: false,
        }),
    },
};

export default config;
