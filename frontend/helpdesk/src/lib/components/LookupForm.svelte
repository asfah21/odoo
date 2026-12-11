<script lang="ts">
    import { tick } from 'svelte';
    import { goto } from '$app/navigation';
    import { base } from '$app/paths';
    import { ApiError, lookupTicket } from '$lib/api';

    export let wide = false;

    let ticketCode = '';
    let contact = '';
    let error = '';
    let submitting = false;

    async function submit(event: SubmitEvent) {
        event.preventDefault();
        if (submitting) return;
        error = '';

        if (!ticketCode.trim() || !contact.trim()) {
            error = 'Isi nomor tiket dan kontak Anda.';
            await tick();
            document.getElementById('lookup-error')?.focus();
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
                    : 'Tiket tidak ditemukan. Coba periksa lagi.';
            await tick();
            document.getElementById('lookup-error')?.focus();
        } finally {
            submitting = false;
        }
    }
</script>

<form onsubmit={submit} novalidate>
    <div class={wide ? 'grid gap-4 sm:grid-cols-2' : 'space-y-4'}>
        <div>
            <label class="field-label" for="lookup-code">Nomor tiket</label>
            <input
                id="lookup-code"
                name="ticket_code"
                class="input tnum"
                bind:value={ticketCode}
                placeholder="00001/II/TKT/GSI-IT/2026"
                autocomplete="off"
                autocapitalize="off"
                spellcheck="false"
                required
            />
        </div>

        <div>
            <label class="field-label" for="lookup-contact">Email atau WhatsApp</label>
            <input
                id="lookup-contact"
                name="contact"
                class="input"
                bind:value={contact}
                placeholder="Kontak saat membuat tiket"
                autocomplete="email"
                spellcheck="false"
                required
            />
        </div>
    </div>

    {#if error}
        <div id="lookup-error" class="alert-error mt-4" role="alert" tabindex="-1">
            {error}
        </div>
    {/if}

    <button
        type="submit"
        class="btn btn-primary mt-4 {wide ? 'w-full sm:w-auto' : 'w-full'}"
        disabled={submitting}
    >
        {submitting ? 'Mencari…' : 'Cek status'}
    </button>
</form>
