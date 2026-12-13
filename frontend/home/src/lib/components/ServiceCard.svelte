<script lang="ts">
    import Icon from './Icon.svelte';

    export let title = '';
    export let description = '';
    export let icon = 'ticket';
    export let locked = false;
    export let lockLabel = 'Perlu login';
    export let onOpen: () => void = () => {};
</script>

<button type="button" class="hm-service" on:click={onOpen}>
    <span class="hm-service-icon" aria-hidden="true">
        <Icon name={icon} size={21} />
    </span>
    <span class="hm-service-body">
        <span class="hm-service-title">{title}</span>
        <span class="hm-service-desc">{description}</span>
    </span>
    {#if locked}
        <span class="hm-service-lock" title={lockLabel}>
            <Icon name="lock" size={15} />
            <span class="hp">{lockLabel}</span>
        </span>
    {:else}
        <span class="hm-service-arrow" aria-hidden="true">
            <Icon name="arrow-up-right" size={18} />
        </span>
    {/if}
</button>
