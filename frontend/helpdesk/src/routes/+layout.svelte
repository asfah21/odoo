<script lang="ts">
    import '../app.css';
    import '$lib/styles/components.css';
    import '$lib/styles/pages.css';
    import { base } from '$app/paths';
    import { page } from '$app/stores';

    $: path = $page.url.pathname.replace(/\/+$/, '') || '/';
    $: basePath = base || '';
    $: onHome = path === (basePath || '/');
    $: onNew = path === `${basePath}/new`;
    $: onTrack = path === `${basePath}/track` || path.startsWith(`${basePath}/t/`);
    $: onSuccess = path === `${basePath}/success`;
    $: showCta = !onHome && !onNew && !onSuccess;
</script>

<svelte:head>
    <title>IT Helpdesk</title>
</svelte:head>

<a class="skip-link" href="#main">Lewati ke konten</a>

<div class="app-shell">
    <header class="site-head">
        <div class="frame site-head-inner">
            <a class="brand" href="{base}/" aria-label="IT Helpdesk GSI, ke beranda">
                <span class="brand-mark" aria-hidden="true">IT</span>
                <span class="brand-word">Helpdesk</span>
                <span class="brand-org" aria-hidden="true">GSI</span>
            </a>

            <nav class="site-nav" aria-label="Navigasi utama">
                <a
                    href="{base}/"
                    class="nav-link"
                    aria-current={onHome ? 'page' : undefined}
                >
                    Beranda
                </a>
                <a
                    href="{base}/track"
                    class="nav-link"
                    aria-current={onTrack ? 'page' : undefined}
                >
                    Lacak tiket
                </a>
            </nav>

            {#if showCta}
                <a href="{base}/new" class="btn btn-primary btn-sm nav-cta">Buat tiket</a>
            {/if}
        </div>
    </header>

    <main id="main">
        <slot />
    </main>

    <footer class="site-foot">
        <div class="frame site-foot-inner">
            <a class="foot-brand" href="{base}/">
                <span class="foot-mark" aria-hidden="true">IT</span>
                <span>Helpdesk</span>
            </a>

            <nav class="foot-links" aria-label="Tautan footer">
                <a href="{base}/new">Buat tiket</a>
                <a href="{base}/track">Lacak tiket</a>
            </nav>

            <p class="foot-note">Kami membalas pada jam kerja.</p>
        </div>
    </footer>
</div>
