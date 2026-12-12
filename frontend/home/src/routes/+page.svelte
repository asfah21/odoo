<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { goto } from '$app/navigation';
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
            description: 'Ajukan laptop, monitor, printer, atau perangkat pendukung kerja.',
            note: 'Butuh persetujuan atasan dan IT.',
            mark: '01',
        },
        {
            type: 'account-request',
            title: 'Permintaan Akun',
            kicker: 'Akses',
            description: 'Minta akun email, Google Workspace, atau akses Accurate.',
            note: 'Akses dibuat setelah diverifikasi IT.',
            mark: '02',
        },
        {
            type: 'material-request',
            title: 'Permintaan Material',
            kicker: 'Material',
            description: 'Ajukan kebutuhan material IT dengan daftar item dan jumlahnya.',
            note: 'Bisa terdiri dari beberapa item.',
            mark: '03',
        },
        {
            type: 'damage-report',
            title: 'Laporan Kerusakan',
            kicker: 'Perbaikan',
            description: 'Laporkan aset yang rusak atau bermasalah agar segera ditangani.',
            note: 'Tim IT akan mengonfirmasi laporan.',
            mark: '04',
        },
    ] as const;

    const officerForms = [
        {
            type: 'handover',
            title: 'Handover Aset',
            description: 'Serah terima satu aset beserta aksesori dan tanda tangan penerima.',
            mark: 'H',
        },
        {
            type: 'item-handover',
            title: 'Serah Terima Item',
            description: 'Serah terima beberapa item sekaligus, termasuk material consumable.',
            mark: 'S',
        },
        {
            type: 'asset-return',
            title: 'Pengembalian Aset',
            description: 'Catat pengembalian aset dari karyawan dan proses stocknya.',
            mark: 'K',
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
            // Let the form page resolve the session; it will redirect only when
            // the visitor is really anonymous.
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

<section class="portal-hero">
    <div class="frame portal-hero-inner">
        <div class="portal-hero-copy">
            <p class="eyebrow eyebrow-light">IT Self Service • {config?.company || 'PT GSI'}</p>
            <h1>
                Satu pintu untuk<br />
                <span>kebutuhan IT Anda.</span>
            </h1>
            <p class="portal-lede">
                Ajukan aset, akun, material, atau laporkan kerusakan tanpa berpindah-pindah
                aplikasi. Semua formulir internal memakai akun Odoo yang sama.
            </p>
            <div class="portal-hero-actions">
                <a class="btn btn-mint" href="/ui/ticket/new">Buat tiket IT</a>
                <a class="btn btn-ghost" href="/ui/ticket/track">Lacak tiket</a>
            </div>
            <div class="portal-note">
                <span class="portal-note-dot" aria-hidden="true"></span>
                Tiket bisa dibuat tanpa login. Semua formulir internal memerlukan login Odoo.
            </div>
        </div>

        <aside class="portal-quick" aria-labelledby="quick-title">
            <div class="quick-head">
                <p class="eyebrow">Akses cepat</p>
                <h2 id="quick-title">Mulai dari sini</h2>
            </div>

            <a class="quick-row quick-row-primary" href="/ui/ticket/new">
                <span class="quick-mark" aria-hidden="true">↗</span>
                <span>
                    <strong>Buat tiket bantuan</strong>
                    <small>Gangguan, permintaan, atau pertanyaan umum</small>
                </span>
            </a>
            <a class="quick-row" href="/ui/ticket/track">
                <span class="quick-mark" aria-hidden="true">⌁</span>
                <span>
                    <strong>Lacak tiket</strong>
                    <small>Cek status dengan kode tiket atau kontak</small>
                </span>
            </a>
            {#if $session.authenticated}
                <a class="quick-row" href="{base}/requests">
                    <span class="quick-mark" aria-hidden="true">◷</span>
                    <span>
                        <strong>Aktivitas saya</strong>
                        <small>{activityTotal || 0} dokumen tercatat</small>
                    </span>
                </a>
            {:else}
                <a class="quick-row" href="/ui/home/login?redirect=%2Fui%2Fhome%2Frequests">
                    <span class="quick-mark" aria-hidden="true">→</span>
                    <span>
                        <strong>Masuk ke portal</strong>
                        <small>Lihat riwayat formulir dan statusnya</small>
                    </span>
                </a>
            {/if}
        </aside>
    </div>
</section>

<section class="portal-section frame" aria-labelledby="forms-title">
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
            <button type="button" class="service-card" on:click={() => openForm(form.type)}>
                <span class="service-top">
                    <span class="service-kicker">{form.kicker}</span>
                    <span class="service-mark" aria-hidden="true">{form.mark}</span>
                </span>
                <span class="service-title">{form.title}</span>
                <span class="service-description">{form.description}</span>
                <span class="service-bottom">
                    <span class="service-note">{form.note}</span>
                    <span class="service-arrow" aria-hidden="true">↗</span>
                </span>
                {#if !$session.authenticated}
                    <span class="service-lock">Perlu login Odoo</span>
                {:else if !$session.employee}
                    <span class="service-lock service-lock-warn">Data karyawan belum terhubung</span>
                {/if}
            </button>
        {/each}
    </div>
</section>

<section class="portal-split frame">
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
                            {item.type_label.slice(0, 1)}
                        </span>
                        <span class="activity-main">
                            <span class="activity-name">{item.name}</span>
                            <span class="activity-meta">
                                {item.type_label} • {formatDate(item.date)}
                                {#if item.summary}• {item.summary}{/if}
                            </span>
                        </span>
                        <StatusBadge code={rowTone(item)} label={rowLabel(item)} />
                        <span class="activity-arrow" aria-hidden="true">→</span>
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
                Alur serah terima, tanda tangan, pengembalian aset, dan fulfillment
                material untuk tim IT.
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
                        <span class="officer-mark" aria-hidden="true">{form.mark}</span>
                        <span>
                            <strong>{form.title}</strong>
                            <small>{form.description}</small>
                        </span>
                        <span class="officer-arrow" aria-hidden="true">↗</span>
                    </button>
                {:else}
                    <div class="officer-item">
                        <span class="officer-mark" aria-hidden="true">{form.mark}</span>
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
                Buka antrean dokumen →
            </a>
        {:else if $session.authenticated}
            <p class="officer-foot">Menu ini hanya dapat digunakan oleh tim IT.</p>
        {:else}
            <p class="officer-foot">Masuk dengan akun IT Officer untuk menggunakan menu ini.</p>
        {/if}
    </aside>
</section>
