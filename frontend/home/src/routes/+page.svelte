<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { goto } from '$app/navigation';
    import Icon from '$lib/components/Icon.svelte';
    import PageHeader from '$lib/components/PageHeader.svelte';
    import ServiceCard from '$lib/components/ServiceCard.svelte';
    import StatusBadge from '$lib/components/StatusBadge.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import {
        ApiError,
        getConfig,
        listRequests,
        type HomeConfig,
        type RequestListItem,
    } from '$lib/api';
    import { loadSession, redirectToLogin, session } from '$lib/session';
    import { formatDate, stateLabel, stateTone as tone } from '$lib/format';

    let config: HomeConfig | null = null;
    let configError = '';
    let activityLoading = false;
    let activityError = '';
    let activity: RequestListItem[] = [];

    $: loginHref = `${base}/login?redirect=${encodeURIComponent(`${base}/`)}`;

    const employeeForms = [
        {
            type: 'asset-request',
            title: 'Permintaan Aset',
            icon: 'laptop',
            description: 'Laptop, monitor, dan printer',
        },
        {
            type: 'account-request',
            title: 'Permintaan Akun',
            icon: 'key',
            description: 'Email, Google Workspace, Accurate',
        },
        {
            type: 'material-request',
            title: 'Permintaan Material',
            icon: 'package',
            description: 'Kabel, adaptor, dan bahan habis pakai',
        },
        {
            type: 'damage-report',
            title: 'Laporan Kerusakan',
            icon: 'alert',
            description: 'Laporkan aset yang bermasalah',
        },
    ] as const;

    const officerForms = [
        {
            type: 'handover',
            title: 'Serah Terima Aset',
            description: 'Satu aset beserta aksesorinya',
            icon: 'handover',
        },
        {
            type: 'item-handover',
            title: 'Serah Terima Item',
            description: 'Beberapa item dalam satu dokumen',
            icon: 'package',
        },
        {
            type: 'asset-return',
            title: 'Pengembalian Aset',
            description: 'Kembalikan aset dan perbarui kondisinya',
            icon: 'return',
        },
    ] as const;

    onMount(async () => {
        const state = await loadSession();
        try {
            config = await getConfig();
        } catch {
            configError = 'Layanan tidak dapat dimuat. Periksa koneksi Anda, lalu coba lagi.';
        }
        if (state.authenticated) {
            await loadActivity();
        }
    });

    async function loadActivity() {
        activityLoading = true;
        activityError = '';
        try {
            const response = await listRequests({ type: 'all', limit: 6 });
            activity = response.items;
        } catch (error) {
            if (error instanceof ApiError && error.status === 401) {
                redirectToLogin(`${base}/requests`);
                return;
            }
            activityError = 'Aktivitas tidak dapat dimuat. Coba lagi.';
        } finally {
            activityLoading = false;
        }
    }

    function openForm(type: string) {
        const path = `${base}/forms/${type}`;
        if ($session.loading) {
            goto(path);
            return;
        }
        if (!$session.authenticated) {
            redirectToLogin(path);
            return;
        }
        goto(path);
    }

    function openRequest(item: RequestListItem) {
        if (!$session.authenticated) {
            redirectToLogin(`${base}/requests/${item.type}/${item.id}`);
            return;
        }
        goto(`${base}/requests/${item.type}/${item.id}`);
    }

    function openOfficerForm(type: string) {
        if (!$session.is_officer) return;
        goto(`${base}/forms/${type}`);
    }

    function rowTone(item: RequestListItem) {
        return tone(item.state);
    }

    function rowLabel(item: RequestListItem) {
        return stateLabel(item.state, item.state_label, {
            type: item.type,
            isOfficer: $session.is_officer,
        });
    }
</script>

<svelte:head>
    <title>{config?.app_name || 'IT Self Service'}</title>
</svelte:head>

<div>
    <PageHeader
        title="Layanan IT"
        lede="Ajukan aset, akun, material, atau laporkan kerusakan. Semua permintaan dan statusnya ada di sini."
    >
        <svelte:fragment slot="actions">
            <a class="btn btn-secondary" href="/ui/ticket/track">
                <Icon name="search" size={16} />
                Lacak tiket
            </a>
            <a class="btn btn-primary" href="/ui/ticket/new">
                <Icon name="plus" size={16} />
                Buat tiket IT
            </a>
        </svelte:fragment>
    </PageHeader>

    <section class="frame home-section" id="layanan" aria-labelledby="layanan-title">
        <div class="section-head">
            <div>
                <h2 id="layanan-title">Formulir layanan</h2>
                <p>Pilih jenis permintaan untuk memulai.</p>
            </div>
            {#if !$session.loading && !$session.authenticated}
                <a class="text-link" href={loginHref}>
                    Masuk untuk mengakses
                    <Icon name="arrow-right" size={14} />
                </a>
            {/if}
        </div>

        {#if configError && !$session.error}
            <div class="alert alert-warn" role="status">{configError}</div>
        {/if}

        <div class="home-services">
            {#each employeeForms as form}
                <ServiceCard
                    title={form.title}
                    description={form.description}
                    icon={form.icon}
                    locked={!$session.loading &&
                        (!$session.authenticated || !$session.employee)}
                    lockLabel={!$session.authenticated ? 'Masuk' : 'Belum terhubung'}
                    onOpen={() => openForm(form.type)}
                />
            {/each}
        </div>
    </section>

    {#if $session.authenticated}
        <section class="frame home-section" aria-labelledby="activity-title">
            <div class="section-head section-head-inline">
                <h2 id="activity-title">Aktivitas terbaru</h2>
                <a class="text-link" href="{base}/requests">
                    Lihat semua
                    <Icon name="arrow-right" size={14} />
                </a>
            </div>

            {#if activityLoading}
                <div class="panel-loading"><Spinner label="Memuat aktivitas…" /></div>
            {:else if activityError}
                <div class="alert alert-error" role="alert">{activityError}</div>
            {:else if activity.length === 0}
                <div class="panel-empty">
                    <h3 class="empty-title">Belum ada aktivitas</h3>
                    <p>Permintaan yang Anda buat akan muncul di sini.</p>
                    <button
                        type="button"
                        class="btn btn-secondary btn-sm"
                        on:click={() => openForm('asset-request')}
                    >
                        Buat permintaan
                    </button>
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
                    {#each activity as item}
                        <button
                            type="button"
                            class="activity-table-row"
                            on:click={() => openRequest(item)}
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
                                <StatusBadge code={rowTone(item)} label={rowLabel(item)} />
                            </span>
                            <span class="activity-arrow" aria-hidden="true">
                                <Icon name="arrow-right" size={16} />
                            </span>
                        </button>
                    {/each}
                </div>
            {/if}
        </section>
    {/if}

    {#if $session.is_officer}
        <section class="frame home-section" aria-labelledby="officer-title">
            <div class="section-head">
                <div>
                    <h2 id="officer-title">Alat IT</h2>
                    <p>Buat dokumen serah terima dan pengembalian aset.</p>
                </div>
                <a class="text-link" href="{base}/requests?scope=all">
                    Buka antrean
                    <Icon name="arrow-right" size={14} />
                </a>
            </div>

            <div class="home-officer">
                {#each officerForms as form}
                    <button
                        type="button"
                        class="hm-officer-item"
                        on:click={() => openOfficerForm(form.type)}
                    >
                        <span class="hm-officer-icon" aria-hidden="true">
                            <Icon name={form.icon} size={16} />
                        </span>
                        <span class="hm-officer-text">
                            <strong>{form.title}</strong>
                            <small>{form.description}</small>
                        </span>
                        <span class="hm-officer-arrow" aria-hidden="true">
                            <Icon name="arrow-up-right" size={15} />
                        </span>
                    </button>
                {/each}
            </div>
        </section>
    {/if}
</div>
