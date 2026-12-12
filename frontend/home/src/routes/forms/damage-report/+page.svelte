<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { page } from '$app/stores';
    import { goto } from '$app/navigation';
    import FormShell from '$lib/components/FormShell.svelte';
    import FieldRow from '$lib/components/FieldRow.svelte';
    import SearchSelect from '$lib/components/SearchSelect.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import {
        ApiError,
        createRequest,
        getConfig,
        getRequest,
        updateRequest,
        type AssetInfo,
        type HomeConfig,
        type LookupOption,
        type RequestDetail,
    } from '$lib/api';
    import { requireSession, redirectToLogin, session } from '$lib/session';
    import { formatDate, todayIso } from '$lib/format';

    let loading = true;
    let employeeMissing = false;
    let loadError = '';
    let error = '';
    let submitting = false;
    let config: HomeConfig | null = null;
    let recordId: number | null = null;
    let reportDate = todayIso();
    let damageType = '';
    let description = '';
    let actionTaken = '';
    let asset: LookupOption | null = null;
    let assetMeta: AssetInfo | null = null;
    let original: RequestDetail | null = null;

    $: assetExtra = { scope: $session.is_officer ? 'all' : 'own' };

    onMount(async () => {
        const state = await requireSession();
        if (!state.authenticated) return;
        if (!state.employee) {
            employeeMissing = true;
            loading = false;
            return;
        }
        try {
            config = await getConfig();
            const rawId = Number($page.url.searchParams.get('id'));
            if (Number.isInteger(rawId) && rawId > 0) {
                const detail = await getRequest('damage-report', rawId);
                if (detail.type !== 'damage-report') {
                    loadError = 'Dokumen ini bukan laporan kerusakan.';
                } else {
                    original = detail;
                    recordId = detail.id;
                    reportDate = detail.date || todayIso();
                    damageType = detail.damage_type || '';
                    description = detail.description || '';
                    actionTaken = detail.action_taken || '';
                    assetMeta = detail.asset || null;
                    asset = detail.asset
                        ? {
                              id: detail.asset.id,
                              label: detail.asset.label,
                              sublabel: [detail.asset.asset_tag, detail.asset.serial]
                                  .filter(Boolean)
                                  .join(' • '),
                              meta: detail.asset as unknown as Record<string, unknown>,
                          }
                        : null;
                    if (!detail.can_edit) {
                        loadError = 'Laporan ini sudah dikonfirmasi dan tidak dapat diubah.';
                    }
                }
            }
        } catch (err) {
            loadError =
                err instanceof Error ? err.message : 'Formulir tidak dapat dimuat.';
        } finally {
            loading = false;
        }
    });

    function selectAsset(option: LookupOption | null) {
        asset = option;
        assetMeta = (option?.meta as AssetInfo | undefined) || null;
    }

    async function save(submit: boolean) {
        error = '';
        if (!asset) {
            error = 'Pilih aset yang mengalami kerusakan.';
            return;
        }
        if (!damageType) {
            error = 'Pilih jenis kerusakan.';
            return;
        }
        if (description.trim().length < 5) {
            error = 'Jelaskan kerusakan minimal 5 karakter.';
            return;
        }
        submitting = true;
        const payload = {
            asset_id: asset.id,
            report_date: reportDate,
            damage_type: damageType,
            description: description.trim(),
            action_taken: actionTaken.trim(),
            submit,
        };
        try {
            const detail = recordId
                ? await updateRequest('damage-report', recordId, payload)
                : await createRequest('damage-report', payload);
            goto(`${base}/requests/${detail.type}/${detail.id}`);
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/forms/damage-report`);
                return;
            }
            error = err instanceof Error ? err.message : 'Laporan gagal disimpan.';
        } finally {
            submitting = false;
        }
    }
</script>

<svelte:head>
    <title>Laporan Kerusakan — IT Self Service</title>
</svelte:head>

{#if loading}
    <section class="frame form-loading"><Spinner label="Menyiapkan formulir…" /></section>
{:else if employeeMissing}
    <section class="frame empty-page">
        <p class="eyebrow">Formulir karyawan</p>
        <h1>Data karyawan belum terhubung</h1>
        <p class="empty-lede">
            Akun Odoo Anda belum memiliki data karyawan. Hubungi tim IT agar akun
            dihubungkan sebelum mengirim laporan.
        </p>
        <a class="btn btn-secondary" href="{base}/">Kembali ke beranda</a>
    </section>
{:else if loadError}
    <section class="frame empty-page">
        <p class="eyebrow">Laporan kerusakan</p>
        <h1>Formulir tidak dapat dibuka</h1>
        <p class="empty-lede">{loadError}</p>
        <a class="btn btn-secondary" href="{base}/requests">Lihat aktivitas</a>
    </section>
{:else}
    <FormShell
        eyebrow="Formulir karyawan"
        title={recordId ? 'Ubah Laporan Kerusakan' : 'Laporan Kerusakan'}
        lede="Laporkan aset yang rusak atau bermasalah. Tim IT akan mengonfirmasi laporan dan menindaklanjuti perbaikan."
        submitLabel={recordId ? 'Simpan dan kirim' : 'Kirim laporan'}
        draftLabel="Simpan draft"
        note="Laporan yang dikirim akan berstatus menunggu konfirmasi IT. Kondisi aset diperbarui setelah dikonfirmasi."
        {submitting}
        {error}
        onSubmit={() => save(true)}
        onDraft={() => save(false)}
    >
        <div class="form-block">
            <div class="form-block-head">
                <h2>Pelapor</h2>
                <p>Diambil otomatis dari akun Odoo yang sedang aktif.</p>
            </div>
            <div class="field-grid">
                <FieldRow label="Nama pelapor" forId="reporter">
                    <input
                        id="reporter"
                        class="input"
                        type="text"
                        readonly
                        value={original?.employee?.name || $session.employee?.name || ''}
                    />
                </FieldRow>
                <FieldRow label="Departemen" forId="department">
                    <input
                        id="department"
                        class="input"
                        type="text"
                        readonly
                        value={original?.employee?.department || $session.employee?.department || '-'}
                    />
                </FieldRow>
            </div>
        </div>

        <div class="form-block">
            <div class="form-block-head">
                <h2>Detail kerusakan</h2>
                <p>Pilih aset Anda dan jelaskan masalah yang terjadi.</p>
            </div>
            <div class="field-grid">
                <FieldRow label="Tanggal laporan" forId="report-date" required>
                    <input
                        id="report-date"
                        class="input"
                        type="date"
                        bind:value={reportDate}
                        required
                    />
                </FieldRow>
                <FieldRow label="Jenis kerusakan" forId="damage-type" required>
                    <select id="damage-type" class="input select" bind:value={damageType} required>
                        <option value="">Pilih jenis kerusakan…</option>
                        {#each config?.choices.damage_types || [] as option}
                            <option value={option.value}>{option.label}</option>
                        {/each}
                    </select>
                </FieldRow>
            </div>
            <FieldRow
                label="Aset"
                forId="damage-asset"
                required
                hint="Hanya aset yang ditugaskan kepada Anda yang dapat dipilih."
            >
                <SearchSelect
                    id="damage-asset"
                    endpoint="/lookups/assets"
                    extra={assetExtra}
                    placeholder="Cari nama aset atau asset tag…"
                    selected={asset}
                    onSelect={selectAsset}
                    required
                />
            </FieldRow>
            <FieldRow
                label="Deskripsi kerusakan"
                forId="description"
                required
                hint="Jelaskan gejala, kapan terjadi, dan dampaknya terhadap pekerjaan."
            >
                <textarea
                    id="description"
                    class="input textarea"
                    rows="5"
                    maxlength="5000"
                    placeholder="Contoh: Layar berkedip dan mati sendiri saat aplikasi dibuka…"
                    bind:value={description}
                ></textarea>
            </FieldRow>
            <FieldRow
                label="Tindakan yang sudah dicoba"
                forId="action-taken"
                hint="Opsional. Misalnya restart, ganti kabel, atau pindah port."
            >
                <textarea
                    id="action-taken"
                    class="input textarea"
                    rows="3"
                    maxlength="5000"
                    bind:value={actionTaken}
                ></textarea>
            </FieldRow>
        </div>

        {#if original && !original.can_edit}
            <div class="alert alert-warn" role="status">
                Laporan ini sudah dikonfirmasi sehingga tidak dapat diubah dari portal.
            </div>
        {/if}

        <svelte:fragment slot="aside">
            {#if assetMeta}
                <div class="aside-card aside-card-asset">
                    <p class="eyebrow">Aset terpilih</p>
                    <p class="aside-value">{assetMeta.label}</p>
                    <div class="summary-row">
                        <span>Asset tag</span>
                        <strong>{assetMeta.asset_tag || '-'}</strong>
                    </div>
                    <div class="summary-row">
                        <span>Serial</span>
                        <strong>{assetMeta.serial || '-'}</strong>
                    </div>
                    <div class="summary-row">
                        <span>Kondisi</span>
                        <strong>{assetMeta.condition_label || '-'}</strong>
                    </div>
                    <div class="summary-row">
                        <span>Pengguna</span>
                        <strong>{assetMeta.employee || '-'}</strong>
                    </div>
                </div>
            {:else}
                <div class="aside-card">
                    <p class="eyebrow">Aset</p>
                    <p class="aside-value">Belum dipilih</p>
                    <p class="aside-hint">
                        Pilih aset yang ditugaskan kepada Anda dari daftar pencarian.
                    </p>
                </div>
            {/if}
            <div class="aside-card aside-card-soft">
                <p class="aside-label">Tanggal laporan</p>
                <p class="aside-value">{formatDate(reportDate)}</p>
                <p class="aside-hint">Tim IT akan menghubungi Anda jika perlu informasi tambahan.</p>
            </div>
        </svelte:fragment>
    </FormShell>
{/if}
