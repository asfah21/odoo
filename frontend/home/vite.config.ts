import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig, loadEnv } from 'vite';

export default defineConfig(({ mode }) => {
    const env = loadEnv(mode, process.cwd(), '');
    const odooUrl = env.ODOO_URL || 'http://localhost:8069';

    return {
        plugins: [sveltekit()],
        server: {
            proxy: {
                '/ui/api': {
                    target: odooUrl,
                    changeOrigin: true,
                },
                '/web': {
                    target: odooUrl,
                    changeOrigin: true,
                },
                '/ui/ticket': {
                    target: odooUrl,
                    changeOrigin: true,
                },
            },
        },
    };
});
