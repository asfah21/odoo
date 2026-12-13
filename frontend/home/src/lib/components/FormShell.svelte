<script lang="ts">
    import { tick } from 'svelte';
    import { base } from '$app/paths';
    import PageHeader from './PageHeader.svelte';

    export let title = '';
    export let lede = '';
    export let submitting = false;
    export let error = '';
    export let submitLabel = 'Kirim';
    export let draftLabel = 'Simpan draf';
    export let onSubmit: () => void = () => {};
    export let onDraft: (() => void) | null = null;
    export let note = '';

    let errorEl: HTMLDivElement | null = null;
    let lastError = '';

    $: if (!error) {
        lastError = '';
    } else if (error !== lastError) {
        lastError = error;
        tick().then(() => errorEl?.focus());
    }

    function handleSubmit(event: SubmitEvent) {
        event.preventDefault();
        if (!submitting) onSubmit();
    }
</script>

<PageHeader
    {title}
    {lede}
    crumbs={[
        { label: 'Beranda', href: `${base}/` },
        { label: title },
    ]}
/>

<section class="form-page">
    <div class="frame form-layout">
        <form class="form-sheet" on:submit={handleSubmit} novalidate>
            <div class="form-sheet-head">
                <p class="form-sheet-note">
                    Kolom bertanda <span class="required-mark">*</span> wajib diisi.
                </p>
            </div>

            <slot />

            {#if error}
                <div
                    class="alert alert-error form-error"
                    role="alert"
                    tabindex="-1"
                    bind:this={errorEl}
                >
                    {error}
                </div>
            {/if}

            <div class="form-actions">
                <p class="form-actions-note">{note}</p>
                <div class="form-actions-buttons">
                    {#if onDraft}
                        <button
                            type="button"
                            class="btn btn-secondary"
                            disabled={submitting}
                            on:click={onDraft}
                        >
                            {draftLabel}
                        </button>
                    {/if}
                    <button type="submit" class="btn btn-primary" disabled={submitting}>
                        {submitting ? 'Menyimpan…' : submitLabel}
                    </button>
                </div>
            </div>
        </form>

        <aside class="form-aside">
            <slot name="aside" />
        </aside>
    </div>
</section>
