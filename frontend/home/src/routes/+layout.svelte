<script lang="ts">
    import '../app.css';
    import '$lib/styles/components.css';
    import '$lib/styles/pages.css';
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { page } from '$app/stores';
    import {
        loadSession,
        logout,
        safeRedirectPath,
        session,
        sessionDisplayName,
    } from '$lib/session';

    onMount(() => {
        loadSession();
    });

    $: path = $page.url.pathname.replace(/\/+$/, '') || '/';
    $: onHome = path === base;
    $: onRequests = path.startsWith(`${base}/requests`);
    $: onTicket = path.startsWith(`${base}/ticket`);
    $: isLogin = path === `${base}/login`;
    $: loginHref = `${base}/login?redirect=${encodeURIComponent(
        safeRedirectPath(`${$page.url.pathname}${$page.url.search}`),
    )}`;
</script>

<svelte:head>
    <title>IT Self Service</title>
</svelte:head>

{#if !isLogin}
    <a class="skip-link" href="#main">Lewati ke konten</a>
{/if}

<div class="app-shell">
    {#if !isLogin}
        <header class="site-head">
            <div class="frame site-head-inner">
                <a class="brand" href="{base}/" aria-label="IT Self Service, ke beranda">
                    <span class="brand-mark" aria-hidden="true">IT</span>
                    <span class="brand-word">Self Service</span>
                    <span class="brand-org" aria-hidden="true">GSI</span>
                </a>

                <nav class="site-nav portal-nav" aria-label="Navigasi utama">
                    <a href="{base}/" class="nav-link" aria-current={onHome ? 'page' : undefined}>
                        Beranda
                    </a>
                    <a
                        href="{base}/requests"
                        class="nav-link"
                        aria-current={onRequests ? 'page' : undefined}
                    >
                        Aktivitas
                    </a>
                    <a
                        href="{base}/ticket"
                        class="nav-link nav-link-ticket"
                        aria-current={onTicket ? 'page' : undefined}
                    >
                        Tiket IT
                    </a>
                </nav>

                <div class="portal-account">
                    {#if $session.loading}
                        <span class="account-loading">Memeriksa sesi…</span>
                    {:else if $session.authenticated}
                        <div class="account-chip" title={$session.user?.email || ''}>
                            <span class="account-avatar" aria-hidden="true">
                                {(sessionDisplayName($session) || '?').slice(0, 1).toUpperCase()}
                            </span>
                            <span class="account-meta">
                                <span class="account-name">{sessionDisplayName($session)}</span>
                                <span class="account-role">
                                    {$session.is_officer ? 'Tim IT' : 'Karyawan'}
                                </span>
                            </span>
                        </div>
                        <button type="button" class="account-logout" on:click={logout}>
                            Keluar
                        </button>
                    {:else}
                        <a class="btn btn-primary btn-sm" href={loginHref}>Masuk</a>
                    {/if}
                </div>
            </div>
        </header>

        {#if $session.error}
            <div class="session-error" role="status">
                <div class="frame session-error-inner">
                    <span>{$session.error}</span>
                    <button type="button" class="link-button" on:click={() => loadSession(true)}>
                        Coba lagi
                    </button>
                </div>
            </div>
        {/if}
    {/if}

    <main id="main">
        <slot />
    </main>

    {#if !isLogin}
        <footer class="site-foot">
            <div class="frame site-foot-inner">
                <a class="foot-brand" href="{base}/">
                    <span class="foot-mark" aria-hidden="true">IT</span>
                    <span>Self Service</span>
                </a>

                <nav class="foot-links" aria-label="Tautan footer">
                    <a href="{base}/">Beranda</a>
                    <a href="{base}/requests">Aktivitas</a>
                    <a href="{base}/ticket">Tiket IT</a>
                </nav>

                <p class="foot-note">Layanan IT · PT GSI Site Wolo</p>
            </div>
        </footer>
    {/if}
</div>
