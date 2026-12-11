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

<section class="shell py-8 sm:py-10">
    <div>
        <nav aria-label="Breadcrumb" class="text-[12.5px] leading-5 text-[var(--muted)]">
            <a href="{base}/" class="hover:text-[var(--text)]">Beranda</a>
            <span class="mx-1.5 text-[var(--line-strong)]" aria-hidden="true">/</span>
            <a href="{base}/track" class="hover:text-[var(--text)]">Lacak tiket</a>
        </nav>

        {#if loading}
            <div class="card card-pad mt-5">
                <Spinner label="Memuat tiket…" />
            </div>
        {:else if error}
            <div class="card card-pad mt-5 sm:p-8">
                <h1 class="text-[24px] font-bold leading-tight">Tiket tidak ditemukan</h1>
                <p class="mt-1.5 max-w-[48ch] text-[14px] leading-6 text-[var(--muted)]">
                    {error}
                </p>
                <div class="mt-5 flex flex-wrap gap-2">
                    <a href="{base}/track" class="btn btn-primary">Coba lagi</a>
                    <a href="{base}/new" class="btn btn-secondary">Buat tiket</a>
                </div>
            </div>
        {:else if ticket}
            <div class="mt-2 flex flex-wrap items-center gap-2.5">
                <span class="tnum text-[12.5px] font-medium text-[var(--muted)]" translate="no">
                    {ticket.ticket_code}
                </span>
                <StatusBadge code={ticket.status_code} label={ticket.status} />
            </div>

            <h1
                class="mt-2 break-words text-[24px] font-bold leading-snug tracking-[-0.02em] sm:text-[28px]"
            >
                {ticket.subject}
            </h1>

            <div class="mt-6 grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_320px]">
                <div class="space-y-4">
                    {#if ticket.resolution}
                        <section
                            class="rounded-[10px] border border-[#cfe3c9] bg-[var(--primary-tint)] p-5"
                            aria-labelledby="resolution-heading"
                        >
                            <h2
                                id="resolution-heading"
                                class="text-[13px] font-bold text-[var(--primary)]"
                            >
                                Penyelesaian
                            </h2>
                            <p class="mt-1.5 whitespace-pre-line break-words text-[13.5px] leading-6">
                                {ticket.resolution}
                            </p>
                        </section>
                    {/if}

                    <section class="card" aria-labelledby="riwayat-heading">
                        <div class="border-b border-[var(--line)] px-5 py-4">
                            <h2 id="riwayat-heading" class="text-[14px] font-bold">Riwayat</h2>
                        </div>

                        <div class="p-5">
                            {#if events.length}
                                <ol>
                                    {#each events as event, index (event.at + event.label)}
                                        <li class="flex gap-3">
                                            <div class="flex flex-col items-center">
                                                <span
                                                    class="mt-[5px] h-2.5 w-2.5 shrink-0 rounded-full {index ===
                                                    0
                                                        ? 'bg-[var(--primary)] ring-4 ring-[var(--primary-soft)]'
                                                        : 'bg-[#c2cddb]'}"
                                                    aria-hidden="true"
                                                ></span>
                                                {#if index < events.length - 1}
                                                    <span
                                                        class="mt-1.5 w-px flex-1 bg-[var(--line)]"
                                                        aria-hidden="true"
                                                    ></span>
                                                {/if}
                                            </div>

                                            <div class="min-w-0 {index < events.length - 1
                                                ? 'pb-5'
                                                : ''}">
                                                <p
                                                    class="text-[13.5px] leading-5 {index === 0
                                                        ? 'font-semibold'
                                                        : 'text-[var(--text-soft)]'}"
                                                >
                                                    {event.label}
                                                </p>
                                                <time
                                                    class="mt-0.5 block text-[12px] leading-5 text-[var(--muted)]"
                                                    datetime={event.at}>{formatDate(event.at)}</time
                                                >
                                            </div>
                                        </li>
                                    {/each}
                                </ol>
                            {:else}
                                <p class="text-[13px] leading-6 text-[var(--muted)]">
                                    Belum ada update. Tim IT akan menghubungi Anda.
                                </p>
                            {/if}
                        </div>
                    </section>

                    <p class="text-[12px] leading-5 text-[var(--muted)]">
                        Catatan internal tim IT tidak ditampilkan di sini.
                    </p>
                </div>

                <aside class="card card-pad">
                    <h2 class="text-[14px] font-bold">Detail tiket</h2>

                    <dl class="mt-2 divide-y divide-[var(--line)]">
                        <div class="py-3 first:pt-1">
                            <dt class="text-[11.5px] font-medium text-[var(--muted)]">Kategori</dt>
                            <dd class="mt-0.5 text-[13px] font-medium">
                                {ticket.category || 'Tanpa kategori'}
                            </dd>
                        </div>
                        <div class="py-3">
                            <dt class="text-[11.5px] font-medium text-[var(--muted)]">Dibuat</dt>
                            <dd class="tnum mt-0.5 text-[13px]">{formatDate(ticket.created_at)}</dd>
                        </div>
                        <div class="py-3">
                            <dt class="text-[11.5px] font-medium text-[var(--muted)]">
                                Diperbarui
                            </dt>
                            <dd class="tnum mt-0.5 text-[13px]">{formatDate(ticket.updated_at)}</dd>
                        </div>
                    </dl>

                    <p class="mt-2 border-t border-[var(--line)] pt-3 text-[12px] leading-5 text-[var(--muted)]">
                        Simpan link halaman ini untuk melihat update berikutnya.
                    </p>
                </aside>
            </div>
        {/if}
    </div>
</section>
