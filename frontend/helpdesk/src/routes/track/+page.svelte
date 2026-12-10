<script lang="ts">
    import { goto } from '$app/navigation';
    import { base } from '$app/paths';
    import { ApiError, lookupTicket } from '$lib/api';

    let ticketCode = '';
    let contact = '';
    let error = '';
    let submitting = false;

    async function submit(event: SubmitEvent) {
        event.preventDefault();
        if (submitting) return;
        error = '';
        if (!ticketCode.trim() || !contact.trim()) {
            error = 'Nomor tiket dan kontak wajib diisi.';
            return;
        }
        submitting = true;
        try {
            const result = await lookupTicket(ticketCode.trim(), contact.trim());
            await goto(`${base}/t/${encodeURIComponent(result.tracking_token)}`);
        } catch (err) {
            error =
                err instanceof ApiError
                    ? err.message
                    : 'Tiket tidak ditemukan. Periksa kembali data Anda.';
        } finally {
            submitting = false;
        }
    }
</script>

<svelte:head>
    <title>Lacak Tiket · IT Helpdesk</title>
</svelte:head>

<section class="page-shell py-8 sm:py-12">
    <div class="mx-auto max-w-xl">
        <a href="{base}/" class="text-sm font-semibold text-slate-500 hover:text-[var(--brand)]">
            ← Kembali
        </a>

        <div class="mt-5 card p-5 sm:p-8">
            <span class="eyebrow">Tracking</span>
            <h1 class="mt-2 text-2xl font-black tracking-tight text-slate-900">Lacak tiket</h1>
            <p class="mt-2 text-sm leading-6 text-slate-500">
                Masukkan nomor tiket dan kontak yang Anda gunakan saat membuat tiket.
            </p>

            <form class="mt-6 space-y-4" onsubmit={submit} novalidate>
                <div>
                    <label class="label" for="ticket-code">Nomor tiket</label>
                    <input
                        id="ticket-code"
                        class="input"
                        bind:value={ticketCode}
                        placeholder="Contoh: 00001/II/TKT/GSI-IT/2026"
                        autocomplete="off"
                        required
                    />
                </div>
                <div>
                    <label class="label" for="track-contact">Email atau WhatsApp</label>
                    <input
                        id="track-contact"
                        class="input"
                        bind:value={contact}
                        placeholder="Kontak yang dipakai saat membuat tiket"
                        autocomplete="email"
                        required
                    />
                </div>

                {#if error}
                    <div class="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700" role="alert">
                        {error}
                    </div>
                {/if}

                <button type="submit" class="btn-primary w-full py-3.5" disabled={submitting}>
                    {submitting ? 'Mencari...' : 'Lacak Tiket'}
                </button>
            </form>

            <p class="mt-5 text-center text-xs text-slate-400">
                Punya link tracking dari email? Buka link tersebut langsung.
            </p>
        </div>
    </div>
</section>
