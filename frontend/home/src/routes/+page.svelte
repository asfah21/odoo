<script lang="ts">
    import '$lib/home.css';
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { goto } from '$app/navigation';
    import Icon from '$lib/components/Icon.svelte';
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

    const employeeForms = [
        {
            type: 'asset-request',
            title: 'Permintaan Aset',
            icon: 'laptop',
            description: 'Laptop, monitor, printer.',
        },
        {
            type: 'account-request',
            title: 'Permintaan Akun',
            icon: 'key',
            description: 'Email, Google Workspace, Accurate.',
        },
        {
            type: 'material-request',
            title: 'Permintaan Material',
            icon: 'package',
            description: 'Kebutuhan material IT.',
        },
        {
            type: 'damage-report',
            title: 'Laporan Kerusakan',
            icon: 'alert',
            description: 'Laporkan aset bermasalah.',
        },
    ] as const;

    const officerForms = [
        {
            type: 'handover',
            title: 'Handover Aset',
            description: 'Serah terima aset.',
            icon: 'handover',
        },
        {
            type: 'item-handover',
            title: 'Serah Terima Item',
            description: 'Serah terima item.',
            icon: 'package',
        },
        {
            type: 'asset-return',
            title: 'Pengembalian Aset',
            description: 'Pengembalian aset.',
            icon: 'return',
        },
    ] as const;

    onMount(async () => {
        const state = await loadSession();
        try {
            config = await getConfig();
        } catch (error) {
            configError =
                error instanceof Error ? error.message : 'Konfigurasi portal gagal dimuat.';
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
            activityError =
                error instanceof Error ? error.message : 'Aktivitas belum dapat dimuat.';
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
    <title>{config?.app_name || 'Layanan IT'}</title>
</svelte:head>

<div class="home-page">
    <section class="frame home-intro">
        <h1>Layanan IT</h1>
        <p class="home-lede">Ajukan aset, akun, material, atau laporkan kerusakan.</p>
        <div class="home-actions">
            <a class="hm-btn hm-btn-primary" href="/ui/ticket/new">
                <Icon name="plus" size={17} />
                Buat tiket
            </a>
            <a class="hm-btn hm-btn-secondary" href="/ui/ticket/track">
                <Icon name="search" size={17} />
                Lacak tiket
            </a>
        </div>
    </section>

    <section class="frame home-section" aria-label="Layanan">
        {#if configError}
            <div class="home-alert" role="status">{configError}</div>
        {/if}

        <div class="home-services">
            {#each employeeForms as form}
                <ServiceCard
                    title={form.title}
                    description={form.description}
                    icon={form.icon}
                    locked={!$session.loading &&
                        (!$session.authenticated || !$session.employee)}
                    lockLabel={!$session.authenticated
                        ? 'Perlu login'
                        : 'Data karyawan belum terhubung'}
                    onOpen={() => openForm(form.type)}
                />
            {/each}
        </div>
    </section>

    {#if $session.authenticated}
        <section class="frame home-section" aria-labelledby="activity-title">
            <div class="home-section-head">
                <h2 id="activity-title">Aktivitas</h2>
                <a class="home-text-link" href="{base}/requests">Lihat semua</a>
            </div>

            {#if activityLoading}
                <div class="home-loading"><Spinner label="Memuat aktivitas…" /></div>
            {:else if activityError}
                <div class="home-alert" role="status">{activityError}</div>
            {:else if activity.length === 0}
                <div class="home-empty">
                    <p>Belum ada dokumen.</p>
                    <button
                        type="button"
                        class="hm-btn hm-btn-secondary"
                        on:click={() => openForm('asset-request')}
                    >
                        Buat permintaan
                    </button>
                </div>
            {:else}
                <div class="home-activity-list">
                    <div class="home-activity-head" aria-hidden="true">
                        <span>Dokumen</span>
                        <span>Jenis</span>
                        <span>Tanggal</span>
                        <span>Status</span>
                        <span></span>
                    </div>
                    {#each activity as item}
                        <button
                            type="button"
                            class="home-activity-row"
                            on:click={() => openRequest(item)}
                        >
                            <span class="home-activity-doc">
                                <span class="home-activity-name">{item.name}</span>
                                {#if item.summary}
                                    <span class="home-activity-summary">{item.summary}</span>
                                {/if}
                            </span>
                            <span class="home-activity-meta">
                                <span class="home-activity-type">{item.type_label}</span>
                                <span class="home-activity-date">{formatDate(item.date)}</span>
                            </span>
                            <span class="home-activity-status">
                                <StatusBadge code={rowTone(item)} label={rowLabel(item)} />
                            </span>
                            <span class="home-activity-arrow" aria-hidden="true">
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
            <div class="home-section-head">
                <h2 id="officer-title">Menu IT</h2>
            </div>

            <div class="home-officer">
                {#each officerForms as form}
                    <button
                        type="button"
                        class="hm-officer-item"
                        on:click={() => openOfficerForm(form.type)}
                    >
                        <span class="hm-officer-icon" aria-hidden="true">
                            <Icon name={form.icon} size={17} />
                        </span>
                        <span class="hm-officer-text">
                            <strong>{form.title}</strong>
                            <small>{form.description}</small>
                        </span>
                        <span class="hm-officer-arrow" aria-hidden="true">
                            <Icon name="arrow-up-right" size={16} />
                        </span>
                    </button>
                {/each}
            </div>

            <a class="home-text-link home-officer-link" href="{base}/requests?scope=all">
                Buka antrean
            </a>
        </section>
    {/if}
</div>
