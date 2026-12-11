<script lang="ts">
    import { page } from '$app/stores';
    import { base } from '$app/paths';
    import { ApiError, formatDate, trackTicket, type PublicTicket, type TimelineEvent } from '$lib/api';
    import TicketStub from '$lib/components/TicketStub.svelte';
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

<section class="shell py-8 sm:py-12">
    <div class="mx-auto max-w-[640px]">
        <a href="{base}/track" class="btn-link">← Lacak tiket lain</a>

        {#if loading}
            <div class="panel mt-6 p-6">
                <Spinner label="Memuat tiket…" />
            </div>
        {:else if error}
            <div class="panel mt-6 p-6 sm:p-8">
                <p class="mono text-[11px] leading-4 text-[var(--ink-faint)]">Tidak ditemukan</p>
                <h1 class="mt-2 text-[24px] font-semibold leading-tight">Tiket ini tidak bisa dibuka</h1>
                <p class="mt-2 max-w-[44ch] text-[14px] leading-6 text-[var(--ink-soft)]">{error}</p>
                <div class="mt-6 flex flex-col gap-2.5 sm:flex-row">
                    <a href="{base}/track" class="btn btn-primary px-5">Coba nomor lain</a>
                    <a href="{base}/new" class="btn btn-outline px-5">Buat tiket baru</a>
                </div>
            </div>
        {:else if ticket}
            <div class="mt-6 space-y-8">
                <div>
                    <TicketStub
                        code={ticket.ticket_code}
                        subject={ticket.subject}
                        status={ticket.status}
                        statusCode={ticket.status_code}
                        createdAt={ticket.created_at}
                        prominent
                    />

                    <dl class="mt-4 grid grid-cols-2 gap-4 border-t border-[var(--rule)] pt-4">
                        <div>
                            <dt class="mono text-[10.5px] leading-4 text-[var(--ink-faint)]">Kategori</dt>
                            <dd class="mt-0.5 text-[13.5px] leading-5">{ticket.category || 'Tanpa kategori'}</dd>
                        </div>
                        <div>
                            <dt class="mono text-[10.5px] leading-4 text-[var(--ink-faint)]">Diperbarui</dt>
                            <dd class="mono mt-0.5 text-[11.5px] leading-5 text-[var(--ink-soft)]">
                                {formatDate(ticket.updated_at)}
                            </dd>
                        </div>
                    </dl>
                </div>

                <section aria-labelledby="timeline-heading">
                    <h2 id="timeline-heading" class="text-[16px] font-semibold leading-6">
                        Perkembangan tiket
                    </h2>

                    {#if events.length}
                        <ol class="mt-3 border-t border-[var(--rule)]">
                            {#each events as event, index (event.at + event.label)}
                                <li
                                    class="grid gap-0.5 border-b border-[var(--rule)] py-3.5 sm:grid-cols-[8.5rem_minmax(0,1fr)] sm:gap-4"
                                >
                                    <time
                                        class="mono text-[11.5px] leading-5 text-[var(--ink-faint)]"
                                        datetime={event.at}>{formatDate(event.at)}</time
                                    >
                                    <p
                                        class="relative pl-4 text-[14px] leading-5 sm:flex sm:items-start sm:gap-2 sm:pl-0 {index ===
                                        0
                                            ? 'font-medium text-[var(--ink)]'
                                            : 'text-[var(--ink-soft)]'}"
                                    >
                                        {#if index === 0}
                                            <span
                                                class="absolute left-0 top-[8px] h-1.5 w-1.5 shrink-0 rounded-full bg-[var(--stamp)] sm:static sm:mt-[7px]"
                                                aria-hidden="true"
                                            ></span>
                                        {/if}
                                        {event.label}
                                    </p>
                                </li>
                            {/each}
                        </ol>
                    {:else}
                        <p class="mt-3 border-t border-[var(--rule)] pt-4 text-[13.5px] leading-6 text-[var(--ink-soft)]">
                            Belum ada perkembangan. Tim IT akan menghubungi Anda lewat kontak yang diisi.
                        </p>
                    {/if}
                </section>

                {#if ticket.resolution}
                    <section
                        class="panel border-l-[3px] border-l-[var(--stamp)] px-5 py-4"
                        aria-labelledby="resolution-heading"
                    >
                        <h2
                            id="resolution-heading"
                            class="mono text-[10.5px] leading-4 text-[var(--ink-faint)]"
                        >
                            Penyelesaian
                        </h2>
                        <p class="mt-1.5 whitespace-pre-line text-[14px] leading-6">
                            {ticket.resolution}
                        </p>
                    </section>
                {/if}

                <p class="text-[12px] leading-5 text-[var(--ink-faint)]">
                    Halaman ini hanya menampilkan informasi publik tiket. Catatan internal tim IT
                    tidak ditampilkan.
                </p>
            </div>
        {/if}
    </div>
</section>
