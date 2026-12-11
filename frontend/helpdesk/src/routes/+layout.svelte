<script lang="ts">
    import '../app.css';
    import { base } from '$app/paths';
    import { page } from '$app/stores';

    $: path = $page.url.pathname.replace(/\/+$/, '');
    $: onTrack = path === `${base}/track` || path.startsWith(`${base}/t/`);
</script>

<svelte:head>
    <title>IT Helpdesk</title>
</svelte:head>

<a class="skip-link" href="#main">Lewati ke konten</a>

<div class="flex min-h-screen flex-col">
    <header
        class="sticky top-0 z-20 border-b border-[var(--rule)] bg-[rgba(242,242,239,0.94)] backdrop-blur-sm"
    >
        <div class="shell flex h-14 items-center justify-between gap-4">
            <a href="{base}/" class="flex items-center gap-2.5 rounded-[2px]">
                <span class="sr-only">IT </span>
                <span
                    class="mono flex h-7 w-7 items-center justify-center rounded-[2px] bg-[var(--ink)] text-[11px] font-medium leading-none text-white"
                    aria-hidden="true">IT</span
                >
                <span class="text-[15px] font-semibold leading-none tracking-[-0.01em]">Helpdesk</span>
                <span class="mono hidden text-[10.5px] leading-none text-[var(--ink-faint)] sm:inline"
                    >GSI</span
                >
            </a>

            <nav class="flex items-center gap-1 sm:gap-3" aria-label="Navigasi utama">
                <a
                    href="{base}/track"
                    class="whitespace-nowrap rounded-[2px] px-1.5 py-2 text-[12.5px] font-medium transition-colors sm:px-2 sm:text-[13px] {onTrack
                        ? 'text-[var(--ink)] underline decoration-[var(--stamp)] decoration-2 underline-offset-[6px]'
                        : 'text-[var(--ink-soft)] hover:text-[var(--ink)]'}"
                    aria-current={onTrack ? 'page' : undefined}
                >
                    Lacak tiket
                </a>
                <a href="{base}/new" class="btn btn-primary h-9 min-h-0 px-3 text-[13px] sm:px-3.5">
                    Buat tiket
                </a>
            </nav>
        </div>
    </header>

    <main id="main" class="flex-1">
        <slot />
    </main>

    <footer class="border-t border-[var(--rule)]">
        <div
            class="shell flex flex-col gap-1 py-6 text-[12.5px] text-[var(--ink-faint)] sm:flex-row sm:items-center sm:justify-between"
        >
            <p>IT Helpdesk GSI</p>
            <p>Butuh bantuan mendesak? Hubungi tim IT langsung.</p>
        </div>
    </footer>
</div>
