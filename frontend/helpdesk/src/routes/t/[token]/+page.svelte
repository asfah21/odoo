<script lang="ts">
    import { page } from '$app/stores';
    import { base } from '$app/paths';
    import { ApiError, formatDate, trackTicket, type PublicTicket } from '$lib/api';
    import StatusBadge from '$lib/components/StatusBadge.svelte';
    import Spinner from '$lib/components/Spinner.svelte';

    let ticket: PublicTicket | null = null;
    let loading = true;
    let error = '';
    let lastToken = '';

    $: token = $page.params.token || '';
    $: if (token && token !== lastToken) {
        lastToken = token;
        void load(token);
    }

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
    <title>Tracking Tiket · IT Helpdesk</title>
</svelte:head>

<section class="page-shell py-8 sm:py-12">
    <div class="mx-auto max-w-2xl">
        <a href="{base}/track" class="text-sm font-semibold text-slate-500 hover:text-[var(--brand)]">
            ← Lacak tiket lain
        </a>

        {#if loading}
            <div class="card mt-5 p-8">
                <Spinner label="Memuat tiket..." />
            </div>
        {:else if error}
            <div class="card mt-5 p-8 text-center">
                <h1 class="text-xl font-bold text-slate-900">Tiket tidak ditemukan</h1>
                <p class="mt-2 text-sm text-slate-500">{error}</p>
                <a href="{base}/track" class="btn-primary mt-6">Coba Lagi</a>
            </div>
        {:else if ticket}
            <div class="mt-5 space-y-4">
                <div class="card p-5 sm:p-7">
                    <div class="flex flex-wrap items-start justify-between gap-3">
                        <div>
                            <p class="text-[11px] font-bold uppercase tracking-[0.16em] text-slate-400">
                                {ticket.ticket_code}
                            </p>
                            <h1 class="mt-1 text-xl font-black tracking-tight text-slate-900 sm:text-2xl">
                                {ticket.subject}
                            </h1>
                            <p class="mt-1 text-sm text-slate-500">
                                {ticket.category || 'Tanpa kategori'} · Dibuat {formatDate(ticket.created_at)}
                            </p>
                        </div>
                        <StatusBadge code={ticket.status_code} label={ticket.status} />
                    </div>
                </div>

                <div class="card p-5 sm:p-7">
                    <h2 class="text-sm font-bold text-slate-900">Perkembangan tiket</h2>
                    {#if ticket.timeline.length}
                        <ol class="mt-4 space-y-4">
                            {#each ticket.timeline as event, index}
                                <li class="flex gap-3">
                                    <span class="mt-1 flex h-2.5 w-2.5 shrink-0 rounded-full {index === ticket.timeline.length - 1
                                        ? 'bg-[var(--brand)]'
                                        : 'bg-slate-300'}"></span>
                                    <div>
                                        <p class="text-sm font-semibold text-slate-800">{event.label}</p>
                                        <p class="text-xs text-slate-400">{formatDate(event.at)}</p>
                                    </div>
                                </li>
                            {/each}
                        </ol>
                    {:else}
                        <p class="mt-3 text-sm text-slate-500">Belum ada update.</p>
                    {/if}
                </div>

                {#if ticket.resolution}
                    <div class="card border-emerald-200 bg-emerald-50/40 p-5 sm:p-7">
                        <h2 class="text-sm font-bold text-emerald-900">Penyelesaian</h2>
                        <p class="mt-2 whitespace-pre-line text-sm leading-6 text-emerald-800">
                            {ticket.resolution}
                        </p>
                    </div>
                {/if}

                <div class="rounded-xl border border-slate-200 bg-white/60 px-4 py-3 text-xs leading-5 text-slate-500">
                    Halaman ini hanya menampilkan informasi publik tiket. Catatan internal tim IT tidak ditampilkan.
                </div>
            </div>
        {/if}
    </div>
</section>
