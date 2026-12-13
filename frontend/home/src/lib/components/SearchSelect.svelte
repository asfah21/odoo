<script lang="ts">
    import Icon from './Icon.svelte';
    import { lookup, type LookupOption } from '$lib/api';

    export let endpoint = '';
    export let extra: Record<string, string> = {};
    export let selected: LookupOption | null = null;
    export let onSelect: (option: LookupOption | null) => void = () => {};
    export let placeholder = 'Cari…';
    export let label = '';
    export let disabled = false;
    export let required = false;
    export let id = `lookup-${Math.random().toString(36).slice(2)}`;

    let container: HTMLDivElement;
    let input: HTMLInputElement;
    let query = selected?.label || '';
    let options: LookupOption[] = [];
    let open = false;
    let loading = false;
    let error = '';
    let activeIndex = -1;
    let editing = false;
    let lastSelectedId: number | null = selected?.id ?? null;
    let debounce: ReturnType<typeof setTimeout> | null = null;
    let requestSerial = 0;

    $: {
        const nextId = selected?.id ?? null;
        if (nextId !== lastSelectedId) {
            lastSelectedId = nextId;
            if (selected) {
                query = selected.label;
                open = false;
            } else if (!editing) {
                query = '';
            }
        }
    }

    async function fetchOptions(term: string) {
        const serial = ++requestSerial;
        loading = true;
        error = '';
        try {
            const response = await lookup(endpoint, term, extra);
            if (serial !== requestSerial) return;
            options = response.items;
            activeIndex = options.length ? 0 : -1;
        } catch (err) {
            if (serial !== requestSerial) return;
            options = [];
            activeIndex = -1;
            error = err instanceof Error ? err.message : 'Pencarian gagal.';
        } finally {
            if (serial === requestSerial) loading = false;
        }
    }

    function scheduleSearch() {
        if (debounce) clearTimeout(debounce);
        debounce = setTimeout(() => fetchOptions(query), 220);
    }

    function handleInput() {
        editing = true;
        if (selected) onSelect(null);
        open = true;
        scheduleSearch();
    }

    function choose(option: LookupOption) {
        editing = false;
        onSelect(option);
        query = option.label;
        selected = option;
        lastSelectedId = option.id;
        open = false;
        error = '';
        input?.focus();
    }

    function clear() {
        editing = false;
        onSelect(null);
        selected = null;
        lastSelectedId = null;
        query = '';
        options = [];
        open = false;
        activeIndex = -1;
        input?.focus();
    }

    function handleFocus() {
        open = true;
        if (!options.length && !loading) fetchOptions(query);
    }

    function handleBlur(event: FocusEvent) {
        const next = event.relatedTarget as Node | null;
        if (next && container?.contains(next)) return;
        open = false;
        editing = false;
    }

    function handleKeydown(event: KeyboardEvent) {
        if (event.key === 'ArrowDown') {
            event.preventDefault();
            open = true;
            if (!options.length && !loading) fetchOptions(query);
            if (options.length) {
                activeIndex = (activeIndex + 1) % options.length;
            }
        } else if (event.key === 'ArrowUp') {
            event.preventDefault();
            open = true;
            if (options.length) {
                activeIndex = (activeIndex - 1 + options.length) % options.length;
            }
        } else if (event.key === 'Enter') {
            if (open && activeIndex >= 0 && options[activeIndex]) {
                event.preventDefault();
                choose(options[activeIndex]);
            }
        } else if (event.key === 'Escape') {
            open = false;
        }
    }
</script>

<div
    class="lookup"
    bind:this={container}
    on:focusout={handleBlur}
>
    {#if label}<label class="lookup-label" for={id}>{label}{#if required}<span class="required-mark" aria-hidden="true">*</span>{/if}</label>{/if}
    <div class="lookup-input-wrap">
        <span class="lookup-icon" aria-hidden="true"><Icon name="search" size={16} /></span>
        <input
            bind:this={input}
            {id}
            class="input lookup-input"
            type="text"
            role="combobox"
            aria-autocomplete="list"
            aria-controls="{id}-listbox"
            aria-expanded={open}
            aria-haspopup="listbox"
            aria-activedescendant={open && activeIndex >= 0 && options[activeIndex]
                ? `${id}-option-${options[activeIndex].id}`
                : undefined}
            autocomplete="off"
            {disabled}
            {required}
            {placeholder}
            bind:value={query}
            on:input={handleInput}
            on:focus={handleFocus}
            on:keydown={handleKeydown}
        />
        {#if selected && !disabled}
            <button type="button" class="lookup-clear" aria-label="Hapus pilihan" on:click={clear}>
                <Icon name="x" size={15} />
            </button>
        {/if}
    </div>

    {#if open}
        <div class="lookup-menu" id="{id}-listbox" role="listbox">
            {#if loading}
                <div class="lookup-state">Mencari…</div>
            {:else if error}
                <div class="lookup-state lookup-state-error">{error}</div>
            {:else if options.length}
                {#each options as option, index}
                    <button
                        type="button"
                        class="lookup-option"
                        class:active={index === activeIndex}
                        id="{id}-option-{option.id}"
                        role="option"
                        aria-selected={selected?.id === option.id}
                        on:mousedown|preventDefault
                        on:click={() => choose(option)}
                        on:mouseenter={() => (activeIndex = index)}
                    >
                        <span class="lookup-option-main">{option.label}</span>
                        {#if option.sublabel}<span class="lookup-option-sub">{option.sublabel}</span>{/if}
                    </button>
                {/each}
            {:else}
                <div class="lookup-state">
                    {query ? 'Tidak ada hasil.' : 'Ketik untuk mencari.'}
                </div>
            {/if}
        </div>
    {/if}
</div>
