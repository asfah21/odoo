<script lang="ts">
    import { page } from '$app/stores';
    import { base } from '$app/paths';
    import {
        ApiError,
        trackTicket,
        type PublicTicket,
        type TimelineEvent,
    } from '$lib/ticket-api';
    import { formatDateTime } from '$lib/format';
    import StatusBadge from '$lib/components/StatusBadge.svelte';
    import StatusRail from '$lib/components/ticket/StatusRail.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import PageHeader from '$lib/components/PageHeader.svelte';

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
    <title>Status tiket · IT Self Service</title>
</svelte:head>

<PageHeader
    title="Status tiket"
    lede="Pantau posisi tiket dan riwayat penanganannya."
    crumbs={[
        { label: 'Beranda', href: `${base}/` },
        { label: 'Tiket IT', href: `${base}/ticket` },
        { label: 'Lacak tiket', href: `${base}/ticket/track` },
        { label: 'Status tiket' },
    ]}
/>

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
                    <a href="{base}/ticket/track" class="btn btn-primary">Coba lagi</a>
                    <a href="{base}/ticket/new" class="btn btn-secondary">Buat tiket</a>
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
                    <strong>{formatDateTime(ticket.updated_at)}</strong>
                </p>
            </div>

            {#if cancelled}
                <div class="notice" role="status">
                    <h2>Tiket dibatalkan</h2>
                    <p>
                        Tiket ini sudah ditutup. Kalau masalahnya masih terjadi, buat tiket baru.
                    </p>
                    <a href="{base}/ticket/new" class="btn btn-secondary">Buat tiket baru</a>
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
                                        {formatDateTime(event.at)}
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
                            <dd>{ticket.category || 'Belum dikategorikan'}</dd>
                        </div>
                        <div class="meta-row">
                            <dt>Dibuat</dt>
                            <dd class="tnum">{formatDateTime(ticket.created_at)}</dd>
                        </div>
                        <div class="meta-row">
                            <dt>Diperbarui</dt>
                            <dd class="tnum">{formatDateTime(ticket.updated_at)}</dd>
                        </div>
                    </dl>

                    <p class="meta-note">
                        Catatan internal tim IT tidak ditampilkan. Simpan link halaman ini untuk
                        melihat pembaruan berikutnya.
                    </p>
                </aside>
            </div>
        {/if}
    </div>
</section>
