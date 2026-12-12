<script lang="ts">
    import Icon from './Icon.svelte';

    export let title = '';
    export let description = '';
    export let kicker = '';
    export let note = '';
    export let icon = 'ticket';
    export let locked = false;
    export let lockLabel = 'Perlu login';
    export let onOpen: () => void = () => {};
</script>

<button type="button" class="ds-service" on:click={onOpen}>
    <span class="ds-service-icon" aria-hidden="true">
        <Icon name={icon} size={19} />
    </span>
    <span class="ds-service-content">
        <span class="ds-service-kicker">{kicker}</span>
        <span class="ds-service-title">{title}</span>
        <span class="ds-service-description">{description}</span>
        <span class="ds-service-footer">
            <span>{note}</span>
            {#if locked}
                <span class="ds-service-badge">{lockLabel}</span>
            {/if}
        </span>
    </span>
    <span class="ds-service-arrow" aria-hidden="true">
        <Icon name="arrow-up-right" size={18} />
    </span>
</button>
