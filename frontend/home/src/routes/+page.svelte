<script lang="ts">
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
    let activityTotal = 0;

    const employeeForms = [
        {
            type: 'asset-request',
            title: 'Permintaan Aset',
            kicker: 'Aset',
            icon: 'laptop',
            description: 'Ajukan laptop, monitor, printer, atau perangkat pendukung kerja.',
            note: 'Butuh persetujuan atasan dan IT.',
        },
        {
            type: 'account-request',
            title: 'Permintaan Akun',
            kicker: 'Akses',
            icon: 'key',
            description: 'Minta akun email, Google Workspace, atau akses Accurate.',
            note: 'Akses dibuat setelah diverifikasi IT.',
        },
        {
            type: 'material-request',
            title: 'Permintaan Material',
            kicker: 'Material',
            icon: 'package',
            description: 'Ajukan kebutuhan material IT dengan daftar item dan jumlahnya.',
            note: 'Bisa terdiri dari beberapa item.',
        },
        {
            type: 'damage-report',
            title: 'Laporan Kerusakan',
            kicker: 'Perbaikan',
            icon: 'alert',
            description: 'Laporkan aset yang rusak atau bermasalah agar segera ditangani.',
            note: 'Tim IT akan mengonfirmasi laporan.',
        },
    ] as const;

    const officerForms = [
        {
            type: 'handover',
            title: 'Handover Aset',
            description: 'Serah terima satu aset beserta aksesori dan tanda tangan penerima.',
            icon: 'handover',
        },
        {
            type: 'item-handover',
            title: 'Serah Terima Item',
            description: 'Serah terima beberapa item sekaligus, termasuk material consumable.',
            icon: 'package',
        },
        {
            type: 'asset-return',
            title: 'Pengembalian Aset',
            description: 'Catat pengembalian aset dari karyawan dan proses stocknya.',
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
            activityTotal = response.total;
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
    <title>IT Self Service — Portal layanan IT</title>
</svelte:head>

<section class="home-hero">
    <div class="frame home-hero-grid">
        <div class="home-hero-copy">
            <p class="eyebrow">IT Self Service · {config?.company || 'PT GSI'}</p>
            <h1>Layanan IT, <span>tanpa ribet.</span></h1>
            <p class="home-lede">
                Satu tempat untuk mengajukan aset, akun, material, dan melaporkan
                kerusakan. Semua formulir internal memakai akun Odoo yang sama.
            </p>
            <div class="home-actions">
                <a class="btn btn-primary" href="/ui/ticket/new">Buat tiket IT</a>
                <a class="btn btn-secondary" href="/ui/ticket/track">Lacak tiket</a>
            </div>
            <div class="home-note">
                <span class="home-note-dot" aria-hidden="true"></span>
                Tiket bisa dibuat tanpa login. Formulir internal memerlukan akun Odoo.
            </div>
        </div>

        <aside class="home-quick" aria-labelledby="quick-title">
            <div class="home-quick-head">
                <div>
                    <p class="eyebrow">Akses cepat</p>
                    <h2 id="quick-title">Mulai dari sini</h2>
                </div>
                <Icon name="ticket" size={21} />
            </div>

            <a class="home-quick-row" href="/ui/ticket/new">
                <span class="home-quick-icon"><Icon name="plus" size={17} /></span>
                <span>
                    <strong>Buat tiket bantuan</strong>
                    <small>Gangguan, permintaan, atau pertanyaan umum</small>
                </span>
                <span class="home-quick-arrow"><Icon name="arrow-up-right" size={16} /></span>
            </a>
            <a class="home-quick-row" href="/ui/ticket/track">
                <span class="home-quick-icon"><Icon name="search" size={17} /></span>
                <span>
                    <strong>Lacak tiket</strong>
                    <small>Cek status dengan kode tiket atau kontak</small>
                </span>
                <span class="home-quick-arrow"><Icon name="arrow-up-right" size={16} /></span>
            </a>
            {#if $session.authenticated}
                <a class="home-quick-row" href="{base}/requests">
                    <span class="home-quick-icon"><Icon name="clock" size={17} /></span>
                    <span>
                        <strong>Aktivitas saya</strong>
                        <small>{activityTotal || 0} dokumen tercatat</small>
                    </span>
                    <span class="home-quick-arrow"><Icon name="arrow-up-right" size={16} /></span>
                </a>
            {:else}
                <a class="home-quick-row" href="/ui/home/login?redirect=%2Fui%2Fhome%2Frequests">
                    <span class="home-quick-icon"><Icon name="user" size={17} /></span>
                    <span>
                        <strong>Masuk ke portal</strong>
                        <small>Lihat riwayat formulir dan statusnya</small>
                    </span>
                    <span class="home-quick-arrow"><Icon name="arrow-up-right" size={16} /></span>
                </a>
            {/if}
        </aside>
    </div>
</section>

<section class="frame home-section" aria-labelledby="forms-title">
    <div class="section-head">
        <div>
            <p class="eyebrow">Formulir karyawan</p>
            <h2 id="forms-title">Apa yang Anda butuhkan?</h2>
        </div>
        <p class="section-note">
            Dokumen baru tersimpan sebagai draft sampai Anda mengirimnya.
            {#if !$session.authenticated}
                Klik formulir untuk masuk dengan akun Odoo.
            {/if}
        </p>
    </div>

    {#if configError}
        <div class="alert alert-warn" role="status">{configError}</div>
    {/if}

    <div class="service-grid">
        {#each employeeForms as form}
            <ServiceCard
                title={form.title}
                kicker={form.kicker}
                description={form.description}
                note={form.note}
                icon={form.icon}
                locked={!$session.authenticated || !$session.employee}
                lockLabel={!$session.authenticated
                    ? 'Perlu login Odoo'
                    : 'Data karyawan belum terhubung'}
                onOpen={() => openForm(form.type)}
            />
        {/each}
    </div>
</section>

<section class="frame home-lower">
    <div class="activity-panel" aria-labelledby="activity-title">
        <div class="panel-head">
            <div>
                <p class="eyebrow">Jejak dokumen</p>
                <h2 id="activity-title">Aktivitas terakhir</h2>
            </div>
            {#if $session.authenticated}
                <a class="text-link" href="{base}/requests">Lihat semua</a>
            {/if}
        </div>

        {#if !$session.authenticated}
            <div class="panel-empty">
                <p>Masuk dengan akun Odoo untuk melihat draft dan status formulir Anda.</p>
                <a class="btn btn-secondary btn-sm" href="/ui/home/login?redirect=%2Fui%2Fhome%2Frequests">
                    Masuk ke portal
                </a>
            </div>
        {:else if activityLoading}
            <div class="panel-loading"><Spinner label="Memuat aktivitas…" /></div>
        {:else if activityError}
            <div class="alert alert-warn" role="status">{activityError}</div>
        {:else if activity.length === 0}
            <div class="panel-empty">
                <p>Belum ada formulir. Mulai dari salah satu layanan di atas.</p>
                <button type="button" class="btn btn-secondary btn-sm" on:click={() => openForm('asset-request')}>
                    Buat permintaan pertama
                </button>
            </div>
        {:else}
            <div class="activity-list">
                {#each activity as item}
                    <button type="button" class="activity-row" on:click={() => openRequest(item)}>
                        <span class="activity-mark" aria-hidden="true">
                            <Icon name="clock" size={15} />
                        </span>
                        <span class="activity-main">
                            <span class="activity-name">{item.name}</span>
                            <span class="activity-meta">
                                {item.type_label} • {formatDate(item.date)}
                                {#if item.summary}• {item.summary}{/if}
                            </span>
                        </span>
                        <StatusBadge code={rowTone(item)} label={rowLabel(item)} />
                        <span class="activity-arrow" aria-hidden="true">
                            <Icon name="arrow-right" size={16} />
                        </span>
                    </button>
                {/each}
            </div>
        {/if}
    </div>

    <aside class="officer-panel" aria-labelledby="officer-title">
        <div class="officer-head">
            <p class="eyebrow">Khusus IT Officer</p>
            <h2 id="officer-title">Dokumen operasional</h2>
            <p class="officer-lede">
                Serah terima, tanda tangan, pengembalian aset, dan fulfillment material
                untuk tim IT.
            </p>
        </div>

        <div class="officer-list">
            {#each officerForms as form}
                {#if $session.is_officer}
                    <button
                        type="button"
                        class="officer-item officer-item-button"
                        on:click={() => openOfficerForm(form.type)}
                    >
                        <span class="officer-mark" aria-hidden="true">
                            <Icon name={form.icon} size={15} />
                        </span>
                        <span>
                            <strong>{form.title}</strong>
                            <small>{form.description}</small>
                        </span>
                        <span class="officer-arrow" aria-hidden="true">
                            <Icon name="arrow-up-right" size={16} />
                        </span>
                    </button>
                {:else}
                    <div class="officer-item">
                        <span class="officer-mark" aria-hidden="true">
                            <Icon name="lock" size={15} />
                        </span>
                        <span>
                            <strong>{form.title}</strong>
                            <small>{form.description}</small>
                        </span>
                        <span class="soon-tag">Khusus IT</span>
                    </div>
                {/if}
            {/each}
        </div>

        {#if $session.is_officer}
            <p class="officer-foot">
                Formulir officer aktif. Buka antrean untuk melihat semua dokumen.
            </p>
            <a class="officer-queue-link" href="{base}/requests?scope=all">
                Buka antrean dokumen
                <Icon name="arrow-up-right" size={14} />
            </a>
        {:else if $session.authenticated}
            <p class="officer-foot">Menu ini hanya dapat digunakan oleh tim IT.</p>
        {:else}
            <p class="officer-foot">Masuk dengan akun IT Officer untuk menggunakan menu ini.</p>
        {/if}
    </aside>
</section>
