<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import type { CreateTicketResponse } from '$lib/api';

    let ticket: CreateTicketResponse | null = null;
    let loaded = false;
    let copied = false;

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
        try {
            await navigator.clipboard.writeText(trackingUrl);
            copied = true;
            setTimeout(() => (copied = false), 2000);
        } catch {
            copied = false;
        }
    }
</script>

<svelte:head>
    <title>Tiket Terkirim · IT Helpdesk</title>
</svelte:head>

<section class="page-shell py-10 sm:py-16">
    <div class="mx-auto max-w-2xl">
        {#if !loaded}
            <div class="card p-8 text-center text-sm text-slate-500">Memuat...</div>
        {:else if !ticket}
            <div class="card p-8 text-center">
                <h1 class="text-xl font-bold text-slate-900">Belum ada tiket terbaru</h1>
                <p class="mt-2 text-sm text-slate-500">
                    Silakan buat tiket baru jika Anda belum mengirimkannya.
                </p>
                <a href="{base}/new" class="btn-primary mt-6">Buat Tiket</a>
            </div>
        {:else}
            <div class="card overflow-hidden">
                <div class="bg-[var(--brand)] px-6 py-8 text-white sm:px-8">
                    <div class="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/15">
                        <svg viewBox="0 0 24 24" class="h-6 w-6" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                            <path d="m5 12 4 4L19 6" stroke-linecap="round" stroke-linejoin="round" />
                        </svg>
                    </div>
                    <h1 class="mt-4 text-2xl font-black">Tiket berhasil dikirim</h1>
                    <p class="mt-1 text-sm text-teal-50/90">
                        Simpan nomor tiket dan link tracking di bawah ini.
                    </p>
                </div>

                <div class="space-y-5 p-6 sm:p-8">
                    <div class="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                        <p class="text-[11px] font-bold uppercase tracking-[0.16em] text-slate-400">Nomor tiket</p>
                        <p class="mt-1 break-all text-xl font-black tracking-tight text-slate-900">
                            {ticket.ticket_code}
                        </p>
                        <p class="mt-2 text-sm text-slate-500">{ticket.subject}</p>
                    </div>

                    <div>
                        <p class="label">Link tracking</p>
                        <div class="flex flex-col gap-2 sm:flex-row">
                            <input class="input text-xs" readonly value={trackingUrl} />
                            <button type="button" class="btn-secondary shrink-0" onclick={copyLink}>
                                {copied ? 'Tersalin' : 'Copy'}
                            </button>
                        </div>
                    </div>

                    <div class="rounded-xl border border-teal-100 bg-teal-50/60 px-4 py-3 text-sm text-teal-800">
                        {#if ticket.estimated_response_hours}
                            Estimasi respons: sekitar {ticket.estimated_response_hours} jam kerja.
                        {:else}
                            Tim IT akan segera menindaklanjuti tiket Anda.
                        {/if}
                    </div>

                    <div class="flex flex-col gap-2 sm:flex-row">
                        <a href={trackingUrl} class="btn-primary flex-1">Buka Tracking</a>
                        <a href="{base}/new" class="btn-secondary flex-1">Buat Tiket Lagi</a>
                    </div>
                </div>
            </div>
        {/if}
    </div>
</section>
