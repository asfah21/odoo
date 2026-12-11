<script lang="ts">
    import '../app.css';
    import { base } from '$app/paths';
    import { page } from '$app/stores';

    $: path = $page.url.pathname.replace(/\/+$/, '') || '/';
    $: onHome = path === (base || '/') || path === '/';
    $: onTrack = path === `${base}/track` || path.startsWith(`${base}/t/`);
</script>

<svelte:head>
    <title>IT Helpdesk</title>
    <meta name="theme-color" content="#ffffff" />
</svelte:head>

<a class="skip-link" href="#main">Lewati ke konten</a>

<div class="flex min-h-screen flex-col">
    <header class="sticky top-0 z-30 border-b border-[var(--line)] bg-white/95 backdrop-blur-sm">
        <div class="shell flex h-16 items-center gap-6">
            <a href="{base}/" class="flex min-w-0 items-center gap-2.5 rounded-[8px]">
                <span
                    class="flex h-8 w-8 shrink-0 items-center justify-center rounded-[8px] bg-[var(--primary)] text-white"
                    aria-hidden="true"
                >
                    <svg
                        viewBox="0 0 24 24"
                        class="h-[18px] w-[18px]"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="2"
                        stroke-linecap="round"
                        stroke-linejoin="round"
                    >
                        <path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 9 9 0 0 1-3.8-.9L3 21l1.9-4.7A8.4 8.4 0 0 1 4 11.5 8.4 8.4 0 0 1 12.5 3h.5a8.4 8.4 0 0 1 8 8.5Z" />
                    </svg>
                </span>
                <span class="truncate text-[15.5px] font-bold tracking-[-0.01em]">IT Helpdesk</span>
                <span class="hidden text-[12px] font-medium text-[var(--muted)] sm:inline">GSI</span>
            </a>

            <nav class="hidden items-center gap-1 md:flex" aria-label="Navigasi utama">
                <a
                    href="{base}/"
                    class="rounded-[7px] px-3 py-2 text-[13px] font-semibold transition-colors {onHome
                        ? 'bg-[var(--primary-soft)] text-[var(--primary)]'
                        : 'text-[var(--muted)] hover:bg-[#f1f4f9] hover:text-[var(--text)]'}"
                    aria-current={onHome ? 'page' : undefined}
                >
                    Beranda
                </a>
                <a
                    href="{base}/track"
                    class="rounded-[7px] px-3 py-2 text-[13px] font-semibold transition-colors {onTrack
                        ? 'bg-[var(--primary-soft)] text-[var(--primary)]'
                        : 'text-[var(--muted)] hover:bg-[#f1f4f9] hover:text-[var(--text)]'}"
                    aria-current={onTrack ? 'page' : undefined}
                >
                    Lacak tiket
                </a>
            </nav>

            {#if !onHome}
                <a href="{base}/new" class="btn btn-primary ml-auto h-9 min-h-0 px-3.5 text-[13px]">
                    Buat tiket
                </a>
            {:else}
                <a
                    href="{base}/track"
                    class="ml-auto text-[13px] font-semibold text-[var(--muted)] hover:text-[var(--text)] md:hidden"
                >
                    Lacak tiket
                </a>
            {/if}
        </div>
    </header>

    <main id="main" class="flex-1">
        <slot />
    </main>

    <footer class="border-t border-[var(--line)] bg-white">
        <div
            class="shell flex flex-col gap-2 py-5 text-[12.5px] leading-5 text-[var(--muted)] sm:flex-row sm:items-center sm:justify-between"
        >
            <p>IT Helpdesk GSI</p>
            <div class="flex flex-wrap items-center gap-x-4 gap-y-1">
                <a class="font-medium hover:text-[var(--text)]" href="{base}/new">Buat tiket</a>
                <a class="font-medium hover:text-[var(--text)]" href="{base}/track">Lacak tiket</a>
                <span class="hidden sm:inline">Urusan mendesak? Hubungi tim IT langsung.</span>
            </div>
        </div>
    </footer>
</div>
