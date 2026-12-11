<script lang="ts">
    import { page } from '$app/stores';
    import { base } from '$app/paths';
    import {
        ApiError,
        formatDate,
        trackTicket,
        type PublicTicket,
        type TimelineEvent,
    } from '$lib/api';
    import StatusBadge from '$lib/components/StatusBadge.svelte';
    import StatusRail from '$lib/components/StatusRail.svelte';
    import Spinner from '$lib/components/Spinner.svelte';

    let ticket: PublicTicket | null = null;
    let loading = true;
    let error = '';
    let lastToken = '';
    let events: TimelineEvent[] = [];

    $: token = $page.params.token || '';
    $: if (token && token !== lastToken) {
        lastToken = token;
        void load(token);
    }
    $: events = ticket ? [...ticket.timeline].reverse() : [];
    $: cancelled = ticket?.status_code === 'cancelled';

    async function load(value: string) {
        loading = true;
        error = '';
        ticket = null;
        try {
            ticket = await trackTicket(value);
        } catch (err) {
            error =
                err instanceof ApiError
                    ? err.message
                    : 'Tiket tidak ditemukan atau link sudah tidak berlaku.';
        } finally {
            loading = false;
        }
    }
</script>

<svelte:head>
    <title>Status tiket — IT Helpdesk</title>
</svelte:head>

<section class="page-head">
    <div class="frame">
        <nav class="crumbs" aria-label="Breadcrumb">
            <a href="{base}/">Beranda</a>
            <span class="sep" aria-hidden="true">/</span>
            <a href="{base}/track">Lacak tiket</a>
        </nav>
        <h1>Status tiket</h1>
        <p class="page-head-lede">Pantau posisi tiket dan riwayat penanganannya.</p>
    </div>
</section>

<section class="ticket-page">
    <div class="frame">
        {#if loading}
            <div class="loading-block">
                <Spinner label="Memuat tiket…" />
            </div>
        {:else if error}
            <div class="empty-page">
                <h1>Tiket tidak ditemukan</h1>
                <p>{error}</p>
                <div class="empty-actions">
                    <a href="{base}/track" class="btn btn-primary">Coba lagi</a>
                    <a href="{base}/new" class="btn btn-outline">Buat tiket</a>
                </div>
            </div>
        {:else if ticket}
            <div class="ticket-head">
                <div>
                    <div class="ticket-meta-line">
                        <span class="ticket-code" translate="no">{ticket.ticket_code}</span>
                        <StatusBadge code={ticket.status_code} label={ticket.status} />
                    </div>
                    <h2>{ticket.subject}</h2>
                </div>

                <p class="ticket-updated">
                    Diperbarui
                    <strong>{formatDate(ticket.updated_at)}</strong>
                </p>
            </div>

            {#if cancelled}
                <div class="notice" role="status">
                    <h2>Tiket dibatalkan</h2>
                    <p>
                        Tiket ini sudah ditutup. Kalau masalahnya masih terjadi, buat tiket baru.
                    </p>
                    <a href="{base}/new" class="btn btn-outline">Buat tiket baru</a>
                </div>
            {:else}
                <StatusRail statusCode={ticket.status_code} />
            {/if}

            {#if ticket.resolution}
                <section class="resolution" aria-labelledby="resolution-heading">
                    <h2 id="resolution-heading">Penyelesaian</h2>
                    <p>{ticket.resolution}</p>
                </section>
            {/if}

            <div class="detail-layout">
                <section class="log" aria-labelledby="log-heading">
                    <h2 id="log-heading">Riwayat</h2>

                    {#if events.length}
                        <ol class="log-list">
                            {#each events as event, index (event.at + event.label)}
                                <li class="log-item" class:is-latest={index === 0}>
                                    <time class="log-time" datetime={event.at}>
                                        {formatDate(event.at)}
                                    </time>
                                    <p class="log-label">{event.label}</p>
                                </li>
                            {/each}
                        </ol>
                    {:else}
                        <p class="log-empty">
                            Belum ada update. Tim IT akan menghubungi Anda.
                        </p>
                    {/if}
                </section>

                <aside class="meta-panel" aria-labelledby="meta-heading">
                    <h2 id="meta-heading" class="side-title">Detail tiket</h2>

                    <dl class="meta-list">
                        <div class="meta-row">
                            <dt>Kategori</dt>
                            <dd>{ticket.category || 'Tanpa kategori'}</dd>
                        </div>
                        <div class="meta-row">
                            <dt>Dibuat</dt>
                            <dd class="tnum">{formatDate(ticket.created_at)}</dd>
                        </div>
                        <div class="meta-row">
                            <dt>Diperbarui</dt>
                            <dd class="tnum">{formatDate(ticket.updated_at)}</dd>
                        </div>
                    </dl>

                    <p class="meta-note">
                        Catatan internal tim IT tidak ditampilkan. Simpan link halaman ini untuk
                        melihat update berikutnya.
                    </p>
                </aside>
            </div>
        {/if}
    </div>
</section>
