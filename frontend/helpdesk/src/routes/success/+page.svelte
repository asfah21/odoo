<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import TicketStub from '$lib/components/TicketStub.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import type { CreateTicketResponse } from '$lib/api';

    let ticket: CreateTicketResponse | null = null;
    let createdAt = '';
    let loaded = false;
    let copied = false;
    let copyFailed = false;

    onMount(() => {
        try {
            const raw = sessionStorage.getItem('helpdesk:last-ticket');
            if (raw) ticket = JSON.parse(raw) as CreateTicketResponse;
            createdAt = sessionStorage.getItem('helpdesk:last-ticket-at') || '';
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

<section class="shell py-10 sm:py-14">
    <div class="mx-auto max-w-[540px]">
        {#if !loaded}
            <div class="panel p-6">
                <Spinner label="Memuat tiket…" />
            </div>
        {:else if !ticket}
            <div class="panel p-6 sm:p-8">
                <p class="mono text-[11px] leading-4 text-[var(--ink-faint)]">Tidak ada tiket terbaru</p>
                <h1 class="mt-2 text-[24px] font-semibold leading-tight">Belum ada tiket yang dikirim</h1>
                <p class="mt-2 text-[14px] leading-6 text-[var(--ink-soft)]">
                    Halaman ini menampilkan tiket terakhir yang dikirim dari browser ini. Buat tiket
                    baru kalau laporan Anda belum masuk.
                </p>
                <div class="mt-6 flex flex-col gap-2.5 sm:flex-row">
                    <a href="{base}/new" class="btn btn-primary px-6">Buat tiket</a>
                    <a href="{base}/track" class="btn btn-outline px-6">Lacak tiket</a>
                </div>
            </div>
        {:else}
            <div class="flex items-start gap-3">
                <span
                    class="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-[#bcd6c6] bg-[var(--ok-soft)] text-[var(--ok)]"
                    aria-hidden="true"
                >
                    <svg viewBox="0 0 24 24" class="h-3.5 w-3.5" fill="none" stroke="currentColor" stroke-width="2.5">
                        <path d="m5 12 4 4L19 6" stroke-linecap="round" stroke-linejoin="round" />
                    </svg>
                </span>
                <div>
                    <h1 class="text-[24px] font-semibold leading-tight sm:text-[27px]">
                        Tiket Anda sudah masuk
                    </h1>
                    <p class="mt-1.5 text-[14px] leading-6 text-[var(--ink-soft)]">
                        Simpan nomor tiket dan link tracking di bawah ini.
                    </p>
                </div>
            </div>

            <div class="mt-7">
                <TicketStub
                    code={ticket.ticket_code}
                    subject={ticket.subject}
                    status={ticket.status}
                    statusCode="new"
                    createdAt={createdAt}
                    prominent
                />
            </div>

            <div class="mt-7">
                <label class="field-label" for="tracking-url">Link tracking</label>
                <div class="flex flex-col gap-2 sm:flex-row">
                    <input
                        id="tracking-url"
                        name="tracking_url"
                        class="input mono text-[12.5px]"
                        readonly
                        value={trackingUrl}
                        onfocus={(event) => event.currentTarget.select()}
                    />
                    <button
                        type="button"
                        class="btn btn-outline shrink-0 px-4"
                        onclick={copyLink}
                        aria-label="Salin link tracking"
                    >
                        {copied ? 'Tersalin' : 'Salin'}
                    </button>
                </div>
                <p class="sr-only" aria-live="polite">
                    {copied ? 'Link tracking disalin ke papan klip.' : ''}
                </p>
                {#if copyFailed}
                    <p class="field-hint text-[var(--danger)]">
                        Tidak bisa menyalin otomatis. Pilih kolom link lalu salin manual.
                    </p>
                {/if}
            </div>

            <div class="mt-6 border-l-[3px] border-[var(--rule-strong)] px-4 py-1">
                <p class="mono text-[10.5px] leading-4 text-[var(--ink-faint)]">Estimasi respons</p>
                <p class="mt-1 text-[13.5px] leading-6 text-[var(--ink-soft)]">
                    {#if ticket.estimated_response_hours}
                        Sekitar {ticket.estimated_response_hours} jam kerja. Tim IT menghubungi Anda
                        lewat kontak yang diisi.
                    {:else}
                        Tim IT akan segera menindaklanjuti laporan Anda.
                    {/if}
                </p>
            </div>

            <div class="mt-7 flex flex-col gap-2.5 sm:flex-row">
                <a href={trackingUrl} class="btn btn-primary flex-1">Buka halaman tracking</a>
                <a href="{base}/new" class="btn btn-outline flex-1">Buat tiket lagi</a>
            </div>
        {/if}
    </div>
</section>
