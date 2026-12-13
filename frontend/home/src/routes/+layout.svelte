<script lang="ts">
    import '../app.css';
    import '../portal.css';
    import '../design-system.css';
    import '../lib/portal-theme.css';
    import '../lib/portal-app.css';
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
    $: onForms = path.startsWith(`${base}/forms`);
    $: isLogin = path === `${base}/login`;
    $: loginHref = `/ui/home/login?redirect=${encodeURIComponent(
        safeRedirectPath(`${$page.url.pathname}${$page.url.search}`),
    )}`;
</script>

<svelte:head>
    <title>IT Self Service</title>
</svelte:head>

{#if !isLogin}
    <a class="skip-link" href="#main">Lewati ke konten</a>
{/if}

<div class="flex min-h-screen flex-col">
    {#if !isLogin}
    <header class="site-head">
        <div class="frame site-head-inner portal-head">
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
                    href="{base}/forms/asset-request"
                    class="nav-link"
                    class:active={onForms}
                    aria-current={onForms ? 'page' : undefined}
                >
                    Formulir
                </a>
                <a href="/ui/ticket" class="nav-link nav-link-ticket">Tiket IT</a>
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
                                {$session.is_officer ? 'IT Officer' : 'Karyawan'}
                            </span>
                        </span>
                    </div>
                    <button type="button" class="nav-link account-logout" on:click={logout}>
                        Keluar
                    </button>
                {:else}
                    <a class="btn btn-mint btn-sm" href={loginHref}>Masuk</a>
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

    <main id="main" class="flex-1">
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
                <a href="{base}/forms/asset-request">Formulir</a>
                <a href="{base}/requests">Aktivitas</a>
                <a href="/ui/ticket">Buat tiket</a>
            </nav>

            <p class="foot-note">Layanan IT • PT GSI Site Wolo</p>
        </div>
    </footer>
    {/if}
</div>
