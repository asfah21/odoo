<script lang="ts">
    import { tick } from 'svelte';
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
            error = 'Isi nomor tiket dan kontak yang dipakai saat membuat tiket.';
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
            await tick();
            document.getElementById('lookup-error')?.focus();
        } finally {
            submitting = false;
        }
    }
</script>

<svelte:head>
    <title>Lacak tiket — IT Helpdesk</title>
</svelte:head>

<section class="shell py-10 sm:py-16">
    <div class="mx-auto max-w-[460px]">
        <a href="{base}/" class="btn-link">← Kembali</a>

        <h1 class="mt-6 text-[26px] font-semibold leading-[1.2] sm:text-[30px]">Lacak tiket</h1>
        <p class="mt-2 max-w-[42ch] text-[14px] leading-6 text-[var(--ink-soft)]">
            Masukkan nomor tiket dan kontak yang Anda pakai saat membuat tiket.
        </p>

        <form class="panel mt-6 px-5 py-1 sm:px-6" onsubmit={submit} novalidate>
            <div class="divide-y divide-[var(--rule)]">
                <div class="py-5">
                    <label class="field-label" for="ticket-code">Nomor tiket</label>
                    <input
                        id="ticket-code"
                        name="ticket_code"
                        class="input mono text-[15px]"
                        bind:value={ticketCode}
                        placeholder="00001/II/TKT/GSI-IT/2026"
                        autocomplete="off"
                        autocapitalize="off"
                        spellcheck="false"
                        required
                    />
                    <p class="field-hint">Tertulis di halaman sukses dan di email konfirmasi.</p>
                </div>

                <div class="py-5">
                    <label class="field-label" for="track-contact">Email atau WhatsApp</label>
                    <input
                        id="track-contact"
                        name="contact"
                        class="input"
                        bind:value={contact}
                        placeholder="Kontak yang dipakai saat membuat tiket"
                        autocomplete="email"
                        spellcheck="false"
                        required
                    />
                </div>

                <div class="py-5">
                    {#if error}
                        <div
                            id="lookup-error"
                            class="mb-4 rounded-[3px] border border-[#e2c2bc] bg-[var(--danger-soft)] px-3.5 py-3 text-[13.5px] font-medium text-[var(--danger)]"
                            role="alert"
                            tabindex="-1"
                        >
                            {error}
                        </div>
                    {/if}

                    <button type="submit" class="btn btn-primary w-full" disabled={submitting}>
                        {submitting ? 'Mencari…' : 'Lacak tiket'}
                    </button>
                </div>
            </div>
        </form>

        <p class="mt-4 text-[12.5px] leading-5 text-[var(--ink-faint)]">
            Punya link tracking dari email? Buka link tersebut langsung, tidak perlu mengisi formulir
            ini.
        </p>
    </div>
</section>
