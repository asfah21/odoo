<script lang="ts">
    export let title = '';
    export let lede = '';
    export let crumbs: { label: string; href?: string }[] = [];
    export let titleId = '';

    $: hasActions = typeof $$slots.actions !== 'undefined';
    $: hasTitleAside = typeof $$slots['title-aside'] !== 'undefined';
</script>

<section class="page-head">
    <div class="frame">
        {#if crumbs.length}
            <nav class="crumbs" aria-label="Breadcrumb">
                {#each crumbs as crumb, index}
                    {#if index > 0}<span aria-hidden="true">/</span>{/if}
                    {#if crumb.href}
                        <a href={crumb.href}>{crumb.label}</a>
                    {:else}
                        <span aria-current={index === crumbs.length - 1 ? 'page' : undefined}>
                            {crumb.label}
                        </span>
                    {/if}
                {/each}
            </nav>
        {/if}

        <div class="page-head-row">
            <div class="page-head-copy">
                <div class="page-head-title">
                    <h1 id={titleId || undefined}>{title}</h1>
                    {#if hasTitleAside}<slot name="title-aside" />{/if}
                </div>
                {#if lede}<p class="page-head-lede">{lede}</p>{/if}
            </div>

            {#if hasActions}
                <div class="page-head-actions">
                    <slot name="actions" />
                </div>
            {/if}
        </div>
    </div>
</section>
