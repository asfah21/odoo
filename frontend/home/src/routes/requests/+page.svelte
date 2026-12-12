<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { goto } from '$app/navigation';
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

    const tabs: { value: Tab; label: string }[] = [
        { value: 'all', label: 'Semua' },
        { value: 'asset-request', label: 'Aset' },
        { value: 'account-request', label: 'Akun' },
        { value: 'material-request', label: 'Material' },
        { value: 'damage-report', label: 'Kerusakan' },
    ];

    let loading = true;
    let error = '';
    let items: RequestListItem[] = [];
    let counts: Partial<Record<RequestType, number>> = {};
    let filter: Tab = 'all';

    $: filtered = filter === 'all' ? items : items.filter((item) => item.type === filter);
    $: total = Object.values(counts).reduce((sum, count) => sum + (count || 0), 0);

    onMount(async () => {
        const state = await requireSession(`${base}/requests`);
        if (!state.authenticated) return;
        try {
            const response = await listRequests({ type: 'all', limit: 50 });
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
    });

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
        <h1>Aktivitas saya</h1>
        <p class="page-head-lede">
            Semua draft dan permintaan yang Anda buat lewat portal, dalam satu tempat.
        </p>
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
        <p class="toolbar-total">{total} dokumen</p>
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
                    <span class="activity-arrow" aria-hidden="true">→</span>
                </button>
            {/each}
        </div>
    {/if}
</section>
