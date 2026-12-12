<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { goto } from '$app/navigation';
    import Icon from '$lib/components/Icon.svelte';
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
        { value: 'handover', label: 'Handover' },
        { value: 'item-handover', label: 'Item' },
        { value: 'asset-return', label: 'Return' },
    ];

    let loading = true;
    let error = '';
    let items: RequestListItem[] = [];
    let counts: Partial<Record<RequestType, number>> = {};
    let filter: Tab = 'all';
    let scope: Scope = 'mine';

    $: tabs = $session.is_officer
        ? [...employeeTabs, ...officerTabs]
        : employeeTabs;
    $: filtered = filter === 'all' ? items : items.filter((item) => item.type === filter);
    $: total = Object.values(counts).reduce((sum, count) => sum + (count || 0), 0);
    $: pageTitle = scope === 'all' ? 'Antrean dokumen' : 'Aktivitas saya';
    $: pageLede =
        scope === 'all'
            ? 'Semua dokumen yang masuk ke meja IT, termasuk permintaan karyawan dan dokumen officer.'
            : 'Semua draft dan permintaan yang Anda buat lewat portal, dalam satu tempat.';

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
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/requests`);
                return;
            }
            error = err instanceof Error ? err.message : 'Aktivitas gagal dimuat.';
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
    <title>Aktivitas — IT Self Service</title>
</svelte:head>

<section class="page-head page-head-compact">
    <div class="frame page-head-inner">
        <nav class="crumbs" aria-label="Breadcrumb">
            <a href="{base}/">Beranda</a>
            <span aria-hidden="true">/</span>
            <span>Aktivitas</span>
        </nav>
        <p class="eyebrow">Riwayat dokumen</p>
        <h1>{pageTitle}</h1>
        <p class="page-head-lede">{pageLede}</p>
    </div>
</section>

<section class="frame activity-page">
    <div class="activity-toolbar">
        <div class="tab-list" role="tablist" aria-label="Filter jenis dokumen">
            {#each tabs as tab}
                <button
                    type="button"
                    class="tab"
                    class:active={filter === tab.value}
                    role="tab"
                    aria-selected={filter === tab.value}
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
                        on:click={() => changeScope('mine')}
                    >
                        Milik saya
                    </button>
                    <button
                        type="button"
                        class="scope-option"
                        class:active={scope === 'all'}
                        on:click={() => changeScope('all')}
                    >
                        Semua
                    </button>
                </div>
            {/if}
            <p class="toolbar-total">{total} dokumen</p>
        </div>
    </div>

    {#if loading}
        <div class="panel-loading"><Spinner label="Memuat aktivitas…" /></div>
    {:else if error}
        <div class="alert alert-error" role="alert">{error}</div>
    {:else if filtered.length === 0}
        <div class="panel-empty panel-empty-large">
            <p class="eyebrow">Belum ada dokumen</p>
            <h2>{filter === 'all' ? 'Mulai dari formulir pertama Anda.' : 'Tidak ada dokumen pada kategori ini.'}</h2>
            <p>
                {filter === 'all'
                    ? 'Permintaan aset, akun, material, dan laporan kerusakan akan muncul di sini.'
                    : 'Coba pilih kategori lain atau buat dokumen baru.'}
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
                        <span class="activity-doc-summary">{item.summary || 'Tanpa ringkasan'}</span>
                    </span>
                    <span class="activity-type">{item.type_label}</span>
                    <span class="activity-date">{formatDate(item.date)}</span>
                    <span class="activity-status">
                        <StatusBadge code={stateTone(item.state)} label={labelFor(item)} />
                    </span>
                    <span class="activity-arrow" aria-hidden="true">
                        <Icon name="arrow-right" size={15} />
                    </span>
                </button>
            {/each}
        </div>
    {/if}
</section>
