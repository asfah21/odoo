<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { goto } from '$app/navigation';
    import Icon from '$lib/components/Icon.svelte';
    import PageHeader from '$lib/components/PageHeader.svelte';
    import StatusBadge from '$lib/components/StatusBadge.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import {
        ApiError,
        listRequests,
        type RequestListItem,
        type RequestType,
    } from '$lib/api';
    import { requireSession, redirectToLogin, session } from '$lib/session';
    import { formatDate, stateLabel, stateTone } from '$lib/format';

    type Tab = RequestType | 'all';
    type Scope = 'mine' | 'all';

    const employeeTabs: { value: Tab; label: string }[] = [
        { value: 'all', label: 'Semua' },
        { value: 'asset-request', label: 'Aset' },
        { value: 'account-request', label: 'Akun' },
        { value: 'material-request', label: 'Material' },
        { value: 'damage-report', label: 'Kerusakan' },
    ];

    const officerTabs: { value: Tab; label: string }[] = [
        { value: 'handover', label: 'Serah terima' },
        { value: 'item-handover', label: 'Serah terima item' },
        { value: 'asset-return', label: 'Pengembalian' },
    ];

    let loading = true;
    let error = '';
    let items: RequestListItem[] = [];
    let counts: Partial<Record<RequestType, number>> = {};
    let totalCount = 0;
    let filter: Tab = 'all';
    let scope: Scope = 'mine';
    let page = 1;
    let loadVersion = 0;

    const pageSize = 20;

    $: tabs = $session.is_officer
        ? [...employeeTabs, ...officerTabs]
        : employeeTabs;
    $: totalPages = Math.max(1, Math.ceil(totalCount / pageSize));
    $: pageStart = totalCount === 0 ? 0 : (page - 1) * pageSize + 1;
    $: pageEnd = Math.min(page * pageSize, totalCount);
    $: pageItems = pageWindow(page, totalPages);

    function pageWindow(current: number, total: number): (number | null)[] {
        if (total <= 7) {
            return Array.from({ length: total }, (_, index) => index + 1);
        }
        const pages: (number | null)[] = [1];
        const start = Math.max(2, current - 1);
        const end = Math.min(total - 1, current + 1);
        if (start > 2) pages.push(null);
        for (let number = start; number <= end; number += 1) {
            pages.push(number);
        }
        if (end < total - 1) pages.push(null);
        pages.push(total);
        return pages;
    }

    onMount(async () => {
        const state = await requireSession(`${base}/requests`);
        if (!state.authenticated) return;
        scope = state.is_officer ? 'all' : 'mine';
        await loadRequests();
    });

    async function loadRequests() {
        const version = ++loadVersion;
        loading = true;
        error = '';
        try {
            const response = await listRequests({
                type: filter,
                scope,
                limit: pageSize,
                offset: (page - 1) * pageSize,
            });
            if (version !== loadVersion) return;
            items = response.items;
            if (filter === 'all') {
                counts = response.counts;
            }
            totalCount = response.total;
        } catch (err) {
            if (version !== loadVersion) return;
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/requests`);
                return;
            }
            error = 'Aktivitas tidak dapat dimuat. Coba lagi.';
        } finally {
            if (version === loadVersion) loading = false;
        }
    }

    function changeScope(next: Scope) {
        if (scope === next) return;
        scope = next;
        filter = 'all';
        page = 1;
        loadRequests();
    }

    function changeFilter(event: Event) {
        filter = (event.currentTarget as HTMLSelectElement).value as Tab;
        page = 1;
        loadRequests();
    }

    async function goToPage(next: number) {
        if (next < 1 || next > totalPages || next === page) return;
        page = next;
        await loadRequests();
        document.querySelector('.activity-table')?.scrollIntoView({ block: 'start' });
    }

    function openItem(item: RequestListItem) {
        goto(`${base}/requests/${item.type}/${item.id}`);
    }

    function labelFor(item: RequestListItem) {
        return stateLabel(item.state, item.state_label, {
            type: item.type,
            isOfficer: $session.is_officer,
        });
    }
</script>

<svelte:head>
    <title>Aktivitas · IT Self Service</title>
</svelte:head>

<PageHeader
    title="Aktivitas"
    lede="Pantau status semua permintaan dan dokumen serah terima."
    crumbs={[
        { label: 'Beranda', href: `${base}/` },
        { label: 'Aktivitas' },
    ]}
/>

<section class="frame activity-page">
    <div class="activity-toolbar">
        <div class="filter-field">
            <label class="filter-label" for="type-filter">Jenis dokumen</label>
            <select
                id="type-filter"
                class="input select filter-select"
                value={filter}
                on:change={changeFilter}
            >
                {#each tabs as tab}
                    <option value={tab.value}>
                        {tab.label}{#if tab.value !== 'all'}{' '}({counts[tab.value] ?? 0}){/if}
                    </option>
                {/each}
            </select>
        </div>
        <div class="toolbar-right">
            {#if $session.is_officer}
                <div class="scope-toggle" role="group" aria-label="Cakupan dokumen">
                    <button
                        type="button"
                        class="scope-option"
                        class:active={scope === 'mine'}
                        aria-pressed={scope === 'mine'}
                        on:click={() => changeScope('mine')}
                    >
                        Milik saya
                    </button>
                    <button
                        type="button"
                        class="scope-option"
                        class:active={scope === 'all'}
                        aria-pressed={scope === 'all'}
                        on:click={() => changeScope('all')}
                    >
                        Semua dokumen
                    </button>
                </div>
            {/if}
            <p class="toolbar-total">{totalCount} dokumen</p>
        </div>
    </div>

    {#if loading}
        <div class="panel-loading"><Spinner label="Memuat aktivitas…" /></div>
    {:else if error}
        <div class="alert alert-error" role="alert">{error}</div>
    {:else if items.length === 0}
        <div class="panel-empty">
            <h2>{filter === 'all' ? 'Belum ada aktivitas' : 'Tidak ada dokumen di kategori ini'}</h2>
            <p>
                {filter === 'all'
                    ? 'Permintaan yang Anda buat akan muncul di sini.'
                    : 'Pilih kategori lain atau buat dokumen baru.'}
            </p>
            <div class="empty-actions">
                <a class="btn btn-primary" href="{base}/forms/asset-request">Buat permintaan</a>
                <a class="btn btn-secondary" href="{base}/ticket/new">Buat tiket IT</a>
            </div>
        </div>
    {:else}
        <div class="activity-table">
            <div class="activity-table-head" aria-hidden="true">
                <span>Dokumen</span>
                <span>Jenis</span>
                <span>Tanggal</span>
                <span>Status</span>
                <span></span>
            </div>
            {#each items as item}
                <button
                    type="button"
                    class="activity-table-row"
                    on:click={() => openItem(item)}
                >
                    <span class="activity-doc">
                        <span class="activity-doc-name">{item.name}</span>
                        {#if item.summary}
                            <span class="activity-doc-summary">{item.summary}</span>
                        {/if}
                    </span>
                    <span class="activity-meta">
                        <span class="activity-type">{item.type_label}</span>
                        <span class="activity-date">{formatDate(item.date)}</span>
                    </span>
                    <span class="activity-status">
                        <StatusBadge code={stateTone(item.state)} label={labelFor(item)} />
                    </span>
                    <span class="activity-arrow" aria-hidden="true">
                        <Icon name="arrow-right" size={16} />
                    </span>
                </button>
            {/each}
        </div>

        {#if totalCount > 0}
            <div class="pagination">
                <p class="pagination-info" aria-live="polite">
                    Menampilkan {pageStart}–{pageEnd} dari {totalCount} dokumen
                </p>

                {#if totalPages > 1}
                    <nav class="pagination-controls" aria-label="Navigasi halaman">
                        <button
                            type="button"
                            class="page-btn"
                            disabled={page === 1}
                            aria-label="Halaman sebelumnya"
                            on:click={() => goToPage(page - 1)}
                        >
                            <Icon name="arrow-left" size={15} />
                        </button>

                        {#each pageItems as item}
                            {#if item === null}
                                <span class="page-gap" aria-hidden="true">…</span>
                            {:else}
                                <button
                                    type="button"
                                    class="page-btn"
                                    aria-current={item === page ? 'page' : undefined}
                                    on:click={() => goToPage(item)}
                                >
                                    {item}
                                </button>
                            {/if}
                        {/each}

                        <button
                            type="button"
                            class="page-btn"
                            disabled={page === totalPages}
                            aria-label="Halaman berikutnya"
                            on:click={() => goToPage(page + 1)}
                        >
                            <Icon name="arrow-right" size={15} />
                        </button>
                    </nav>
                {/if}
            </div>
        {/if}
    {/if}
</section>
