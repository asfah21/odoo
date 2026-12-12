<script lang="ts">
    export let label = '';
    export let forId = '';
    export let hint = '';
    export let error = '';
    export let required = false;
</script>

<div class="field-row" class:has-error={Boolean(error)}>
    <div class="field-row-label">
        {#if label}
            <label for={forId}>
                {label}
                {#if required}<span class="required-mark" aria-hidden="true">*</span>{/if}
            </label>
        {/if}
        {#if hint}<p class="field-hint">{hint}</p>{/if}
    </div>
    <div class="field-row-control">
        <slot />
        {#if error}<p class="field-error">{error}</p>{/if}
    </div>
</div>
