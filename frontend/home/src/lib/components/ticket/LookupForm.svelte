<script lang="ts">
    import { tick } from 'svelte';
    import { goto } from '$app/navigation';
    import { base } from '$app/paths';
    import { ApiError, lookupTicket } from '$lib/ticket-api';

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
            await goto(`${base}/ticket/t/${encodeURIComponent(result.tracking_token)}`);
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

<form class="lookup-form" class:is-wide={wide} onsubmit={submit} novalidate>
    <div class="lookup-fields" class:is-wide={wide}>
        <div>
            <label class="field-label" for="lookup-code">
                Nomor tiket <span class="required-mark" aria-hidden="true">*</span>
            </label>
            <input
                id="lookup-code"
                name="ticket_code"
                class="input tnum"
                bind:value={ticketCode}
                placeholder="00001/II/TKT/GSI-IT/2026"
                autocomplete="off"
                autocapitalize="off"
                spellcheck="false"
                aria-invalid={error ? 'true' : undefined}
                aria-describedby={error ? 'lookup-error' : undefined}
                required
            />
        </div>

        <div>
            <label class="field-label" for="lookup-contact">
                Email atau WhatsApp <span class="required-mark" aria-hidden="true">*</span>
            </label>
            <input
                id="lookup-contact"
                name="contact"
                class="input"
                bind:value={contact}
                placeholder="Kontak saat membuat tiket"
                autocomplete="email"
                spellcheck="false"
                aria-invalid={error ? 'true' : undefined}
                aria-describedby={error ? 'lookup-error' : undefined}
                required
            />
        </div>
    </div>

    {#if error}
        <div id="lookup-error" class="alert alert-error" role="alert" tabindex="-1">
            {error}
        </div>
    {/if}

    <div class="lookup-actions">
        <button
            type="submit"
            class="btn btn-primary btn-block"
            disabled={submitting}
            aria-busy={submitting}
        >
            {submitting ? 'Mencari…' : 'Cek status'}
        </button>
    </div>
</form>
