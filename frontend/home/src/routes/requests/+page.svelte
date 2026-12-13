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

    $: tabs = $session.is_officer
        ? [...employeeTabs, ...officerTabs]
        : employeeTabs;
    $: filtered = filter === 'all' ? items : items.filter((item) => item.type === filter);

    onMount(async () => {
        const state = await requireSession(`${base}/requests`);
        if (!state.authenticated) return;
        scope = state.is_officer ? 'all' : 'mine';
        await loadRequests();
    });

    async function loadRequests() {
        loading = true;
        error = '';
        try {
            const response = await listRequests({
                type: 'all',
                scope,
                limit: 50,
            });
            items = response.items;
            counts = response.counts;
            totalCount = response.total;
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/requests`);
                return;
            }
            error = 'Aktivitas tidak dapat dimuat. Coba lagi.';
        } finally {
            loading = false;
        }
    }

    function changeScope(next: Scope) {
        if (scope === next) return;
        scope = next;
        filter = 'all';
        loadRequests();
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
        <div class="tab-list" role="group" aria-label="Filter jenis dokumen">
            {#each tabs as tab}
                <button
                    type="button"
                    class="tab"
                    class:active={filter === tab.value}
                    aria-pressed={filter === tab.value}
                    on:click={() => (filter = tab.value)}
                >
                    {tab.label}
                    {#if tab.value !== 'all' && counts[tab.value]}
                        <span class="tab-count">{counts[tab.value]}</span>
                    {/if}
                </button>
            {/each}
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
    {:else if filtered.length === 0}
        <div class="panel-empty">
            <h2>{filter === 'all' ? 'Belum ada aktivitas' : 'Tidak ada dokumen di kategori ini'}</h2>
            <p>
                {filter === 'all'
                    ? 'Permintaan yang Anda buat akan muncul di sini.'
                    : 'Pilih kategori lain atau buat dokumen baru.'}
            </p>
            <div class="empty-actions">
                <a class="btn btn-primary" href="{base}/forms/asset-request">Buat permintaan</a>
                <a class="btn btn-secondary" href="/ui/ticket/new">Buat tiket IT</a>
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
            {#each filtered as item}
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
    {/if}
</section>
