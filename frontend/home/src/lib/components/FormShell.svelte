<script lang="ts">
    import { base } from '$app/paths';

    export let eyebrow = 'Formulir';
    export let title = '';
    export let lede = '';
    export let submitting = false;
    export let error = '';
    export let submitLabel = 'Kirim';
    export let draftLabel = 'Simpan draft';
    export let onSubmit: () => void = () => {};
    export let onDraft: (() => void) | null = null;
    export let note = '';

    function handleSubmit(event: SubmitEvent) {
        event.preventDefault();
        if (!submitting) onSubmit();
    }
</script>

<section class="page-head">
    <div class="frame page-head-inner">
        <nav class="crumbs" aria-label="Breadcrumb">
            <a href="{base}/">Beranda</a>
            <span aria-hidden="true">/</span>
            <span>{title}</span>
        </nav>
        <p class="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p class="page-head-lede">{lede}</p>
    </div>
</section>

<section class="form-page">
    <div class="frame form-layout">
        <form class="form-sheet" on:submit={handleSubmit} novalidate>
            <div class="form-sheet-head">
                <p class="eyebrow">Detail formulir</p>
                <p class="form-sheet-note">Kolom bertanda <span class="required-mark">*</span> wajib diisi.</p>
            </div>

            <slot />

            {#if error}
                <div class="alert alert-error" role="alert">{error}</div>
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
