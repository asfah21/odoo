<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import StatusBadge from '$lib/components/StatusBadge.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import type { CreateTicketResponse } from '$lib/api';

    let ticket: CreateTicketResponse | null = null;
    let loaded = false;
    let copied = false;
    let copyFailed = false;

    onMount(() => {
        try {
            const raw = sessionStorage.getItem('helpdesk:last-ticket');
            if (raw) ticket = JSON.parse(raw) as CreateTicketResponse;
        } catch {
            ticket = null;
        }
        loaded = true;
    });

    $: trackingUrl =
        ticket?.tracking_url ||
        (ticket && typeof window !== 'undefined'
            ? `${window.location.origin}${base}/t/${ticket.tracking_token}`
            : '');

    async function copyLink() {
        if (!trackingUrl) return;
        copyFailed = false;
        try {
            await navigator.clipboard.writeText(trackingUrl);
            copied = true;
            setTimeout(() => (copied = false), 2500);
        } catch {
            copied = false;
            copyFailed = true;
        }
    }
</script>

<svelte:head>
    <title>Tiket terkirim — IT Helpdesk</title>
</svelte:head>

<section class="page-head">
    <div class="frame">
        <nav class="crumbs" aria-label="Breadcrumb">
            <a href="{base}/">Beranda</a>
            <span class="sep" aria-hidden="true">/</span>
            <span>Tiket terkirim</span>
        </nav>
        <h1>Tiket terkirim</h1>
        <p class="page-head-lede">
            Simpan nomor tiket dan link di bawah. Kami hubungi lewat kontak yang diisi.
        </p>
    </div>
</section>

<section class="success-page">
    <div class="frame">
        {#if !loaded}
            <div class="loading-block">
                <Spinner label="Memuat tiket…" />
            </div>
        {:else if !ticket}
            <div class="empty-page">
                <h1>Belum ada tiket</h1>
                <p>
                    Halaman ini menampilkan tiket terakhir yang dikirim dari browser ini.
                </p>
                <div class="empty-actions">
                    <a href="{base}/new" class="btn btn-primary">Buat tiket</a>
                    <a href="{base}/track" class="btn btn-outline">Lacak tiket</a>
                </div>
            </div>
        {:else}
            <div class="success-layout">
                <div class="receipt">
                    <div class="receipt-code">
                        <p class="receipt-label">Nomor tiket</p>
                        <p class="ticket-code-lg" translate="no">{ticket.ticket_code}</p>
                    </div>

                    <div class="receipt-status">
                        <StatusBadge code="new" label={ticket.status} />
                    </div>
                    <p class="receipt-subject">{ticket.subject}</p>

                    <div class="tracking-block">
                        <label class="field-label" for="tracking-url">
                            Link untuk memantau tiket
                        </label>
                        <div class="tracking-row">
                            <input
                                id="tracking-url"
                                name="tracking_url"
                                class="input tnum"
                                readonly
                                value={trackingUrl}
                                onfocus={(event) => event.currentTarget.select()}
                            />
                            <button
                                type="button"
                                class="btn btn-secondary"
                                onclick={copyLink}
                                disabled={!trackingUrl}
                            >
                                {copied ? 'Tersalin' : 'Salin link'}
                            </button>
                        </div>
                        <p class="field-hint">Buka kapan saja. Tidak perlu login.</p>
                        <a href={trackingUrl} class="btn btn-primary tracking-open">Buka tracking</a>
                        <p class="sr-only" aria-live="polite">
                            {copied ? 'Link tracking disalin.' : ''}
                        </p>
                        {#if copyFailed}
                            <p class="field-error">
                                Tidak bisa menyalin otomatis. Pilih kolom link lalu salin manual.
                            </p>
                        {/if}
                    </div>

                    <p class="note-strip">
                        {#if ticket.estimated_response_hours}
                            Tim IT biasanya membalas dalam sekitar
                            {ticket.estimated_response_hours} jam kerja.
                        {:else}
                            Tim IT akan segera menindaklanjuti laporan Anda.
                        {/if}
                    </p>
                </div>

                <aside class="next-panel" aria-labelledby="next-heading">
                    <h2 id="next-heading" class="side-title">Selanjutnya</h2>

                    <ol class="next-steps">
                        <li class="next-step">
                            <p>
                                <strong>Kami hubungi Anda</strong> bila perlu detail tambahan.
                            </p>
                        </li>
                        <li class="next-step">
                            <p>
                                <strong>Status berubah</strong> di halaman tracking.
                            </p>
                        </li>
                    </ol>

                    <div class="next-actions">
                        <a href="{base}/new" class="btn btn-outline btn-block">Buat tiket lagi</a>
                    </div>
                </aside>
            </div>
        {/if}
    </div>
</section>
