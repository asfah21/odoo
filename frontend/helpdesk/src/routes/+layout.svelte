<script lang="ts">
    import '../app.css';
    import { base } from '$app/paths';
</script>

<svelte:head>
    <title>IT Helpdesk</title>
</svelte:head>

<div class="flex min-h-screen flex-col">
    <header class="sticky top-0 z-20 border-b border-slate-200/70 bg-white/85 backdrop-blur">
        <div class="page-shell flex h-16 items-center justify-between">
            <a href="{base}/" class="flex items-center gap-3">
                <span class="flex h-9 w-9 items-center justify-center rounded-xl bg-[var(--brand)] text-white shadow-sm">
                    <svg viewBox="0 0 24 24" class="h-5 w-5" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                        <path d="M4 7.5A2.5 2.5 0 0 1 6.5 5h11A2.5 2.5 0 0 1 20 7.5v2a2.5 2.5 0 0 0 0 5v2A2.5 2.5 0 0 1 17.5 19h-11A2.5 2.5 0 0 1 4 16.5v-2a2.5 2.5 0 0 0 0-5v-2Z" />
                        <path d="M9 9h6M9 12h6M9 15h3" stroke-linecap="round" />
                    </svg>
                </span>
                <span class="leading-tight">
                    <span class="block text-sm font-extrabold tracking-tight text-slate-900">IT Helpdesk</span>
                    <span class="block text-[11px] font-medium text-slate-500">Bantuan tanpa ribet</span>
                </span>
            </a>

            <nav class="flex items-center gap-1 sm:gap-2" aria-label="Navigasi utama">
                <a href="{base}/track" class="btn-ghost px-3 py-2 text-xs sm:text-sm">Lacak Tiket</a>
                <a href="{base}/new" class="btn-primary px-4 py-2 text-xs sm:text-sm">Buat Tiket</a>
            </nav>
        </div>
    </header>

    <main class="flex-1">
        <slot />
    </main>

    <footer class="border-t border-slate-200/70 bg-white/60">
        <div class="page-shell flex flex-col gap-2 py-6 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between">
            <p>IT Helpdesk · Dibuat untuk bantuan yang lebih cepat.</p>
            <p>Butuh bantuan darurat? Hubungi tim IT langsung.</p>
        </div>
    </footer>
</div>
