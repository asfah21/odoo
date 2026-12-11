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

<section class="shell py-8 sm:py-10">
    <div>
        {#if !loaded}
            <div class="card card-pad">
                <Spinner label="Memuat tiket…" />
            </div>
        {:else if !ticket}
            <div class="card card-pad sm:p-8">
                <h1 class="text-[24px] font-bold leading-tight">Belum ada tiket</h1>
                <p class="mt-1.5 max-w-[48ch] text-[14px] leading-6 text-[var(--muted)]">
                    Halaman ini menampilkan tiket terakhir yang dikirim dari browser ini.
                </p>
                <div class="mt-5 flex flex-wrap gap-2">
                    <a href="{base}/new" class="btn btn-primary">Buat tiket</a>
                    <a href="{base}/track" class="btn btn-secondary">Lacak tiket</a>
                </div>
            </div>
        {:else}
            <nav aria-label="Breadcrumb" class="text-[12.5px] leading-5 text-[var(--muted)]">
                <a href="{base}/" class="hover:text-[var(--text)]">Beranda</a>
                <span class="mx-1.5 text-[var(--line-strong)]" aria-hidden="true">/</span>
                <span class="font-medium text-[var(--text)]">Tiket terkirim</span>
            </nav>

            <div class="mt-2 flex items-start gap-3">
                <span
                    class="mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[var(--primary-soft)] text-[var(--primary)]"
                    aria-hidden="true"
                >
                    <svg
                        viewBox="0 0 24 24"
                        class="h-5 w-5"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="2.5"
                        stroke-linecap="round"
                        stroke-linejoin="round"
                    >
                        <path d="m5 12 4 4L19 6" />
                    </svg>
                </span>
                <div>
                    <h1
                        class="text-[26px] font-bold leading-tight tracking-[-0.02em] sm:text-[30px]"
                    >
                        Tiket terkirim
                    </h1>
                    <p class="mt-1 text-[14px] leading-6 text-[var(--muted)]">
                        Simpan nomor tiket ini. Kami hubungi Anda lewat kontak yang diisi.
                    </p>
                </div>
            </div>

            <div class="mt-6 grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_300px]">
                <div class="card p-5 sm:p-6">
                    <div class="flex flex-wrap items-start justify-between gap-3">
                        <div class="min-w-0">
                            <p class="text-[12px] font-medium text-[var(--muted)]">Nomor tiket</p>
                            <p
                                class="tnum mt-1 break-all text-[19px] font-bold leading-7"
                                translate="no">{ticket.ticket_code}</p
                            >
                        </div>
                        <StatusBadge code="new" label={ticket.status} />
                    </div>

                    <p class="mt-3 text-[14px] leading-6">{ticket.subject}</p>

                    <div class="mt-5 border-t border-[var(--line)] pt-5">
                        <label class="field-label" for="tracking-url">
                            Link untuk memantau tiket
                        </label>
                        <div class="flex flex-col gap-2 sm:flex-row">
                            <input
                                id="tracking-url"
                                name="tracking_url"
                                class="input text-[13px]"
                                readonly
                                value={trackingUrl}
                                onfocus={(event) => event.currentTarget.select()}
                            />
                            <button
                                type="button"
                                class="btn btn-secondary shrink-0"
                                onclick={copyLink}
                            >
                                {copied ? 'Tersalin' : 'Salin link'}
                            </button>
                        </div>
                        <p class="field-hint">Buka kapan saja. Tidak perlu login.</p>
                        <p class="sr-only" aria-live="polite">
                            {copied ? 'Link tracking disalin.' : ''}
                        </p>
                        {#if copyFailed}
                            <p class="field-error">
                                Tidak bisa menyalin otomatis. Pilih kolom link lalu salin manual.
                            </p>
                        {/if}
                    </div>

                    <div
                        class="mt-5 rounded-[8px] bg-[var(--primary-tint)] px-4 py-3 text-[13px] leading-5 text-[#2f4a2b]"
                    >
                        {#if ticket.estimated_response_hours}
                            Tim IT biasanya membalas dalam sekitar
                            {ticket.estimated_response_hours} jam kerja.
                        {:else}
                            Tim IT akan segera menindaklanjuti laporan Anda.
                        {/if}
                    </div>
                </div>

                <aside class="card card-pad">
                    <h2 class="text-[14px] font-bold">Selanjutnya</h2>
                    <ol class="mt-3 space-y-3">
                        <li class="flex gap-2.5">
                            <span
                                class="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#f1f4f9] text-[11px] font-bold text-[var(--text-soft)]"
                                aria-hidden="true">1</span
                            >
                            <p class="text-[13px] leading-5">
                                <span class="font-semibold">Kami hubungi Anda</span> bila perlu detail
                                tambahan.
                            </p>
                        </li>
                        <li class="flex gap-2.5">
                            <span
                                class="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#f1f4f9] text-[11px] font-bold text-[var(--text-soft)]"
                                aria-hidden="true">2</span
                            >
                            <p class="text-[13px] leading-5">
                                <span class="font-semibold">Pantau status</span> lewat link tracking.
                            </p>
                        </li>
                    </ol>

                    <div class="mt-4 space-y-2 border-t border-[var(--line)] pt-4">
                        <a href={trackingUrl} class="btn btn-primary w-full">Buka tracking</a>
                        <a href="{base}/new" class="btn btn-outline w-full">Buat tiket lagi</a>
                    </div>
                </aside>
            </div>
        {/if}
    </div>
</section>
