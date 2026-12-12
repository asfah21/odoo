<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { page } from '$app/stores';
    import { goto } from '$app/navigation';
    import FormShell from '$lib/components/FormShell.svelte';
    import FieldRow from '$lib/components/FieldRow.svelte';
    import Icon from '$lib/components/Icon.svelte';
    import SearchSelect from '$lib/components/SearchSelect.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import {
        ApiError,
        createRequest,
        getConfig,
        getRequest,
        updateRequest,
        type AccessoryLine,
        type Employee,
        type HomeConfig,
        type LookupOption,
        type RequestDetail,
    } from '$lib/api';
    import { requireSession, redirectToLogin, session } from '$lib/session';
    import { todayIso } from '$lib/format';

    interface EditableAccessory {
        key: string;
        id?: number;
        name: string;
        quantity: number;
        condition: string;
        serial_number: string;
    }

    let loading = true;
    let notOfficer = false;
    let loadError = '';
    let error = '';
    let submitting = false;
    let config: HomeConfig | null = null;
    let recordId: number | null = null;
    let handoverDate = todayIso();
    let notes = '';
    let sender: LookupOption | null = null;
    let receiver: LookupOption | null = null;
    let asset: LookupOption | null = null;
    let accessories: EditableAccessory[] = [];

    function employeeOption(employee: Employee | null | undefined): LookupOption | null {
        if (!employee) return null;
        return {
            id: employee.id,
            label: employee.name,
            sublabel: [employee.department, employee.job_title].filter(Boolean).join(' • '),
        };
    }

    function newAccessory(): EditableAccessory {
        return {
            key: `new-${Date.now()}-${Math.random().toString(36).slice(2)}`,
            name: '',
            quantity: 1,
            condition: 'good',
            serial_number: '',
        };
    }

    function fromAccessory(line: AccessoryLine): EditableAccessory {
        return {
            key: `line-${line.id}`,
            id: line.id,
            name: line.name,
            quantity: line.quantity,
            condition: line.condition || 'good',
            serial_number: line.serial_number || '',
        };
    }

    onMount(async () => {
        const state = await requireSession();
        if (!state.authenticated) return;
        if (!state.is_officer) {
            notOfficer = true;
            loading = false;
            return;
        }
        try {
            config = await getConfig();
            if (!sender && state.employee) {
                sender = employeeOption(state.employee);
            }
            const rawId = Number($page.url.searchParams.get('id'));
            if (Number.isInteger(rawId) && rawId > 0) {
                const detail = await getRequest('handover', rawId);
                if (detail.type !== 'handover') {
                    loadError = 'Dokumen ini bukan Handover Aset.';
                } else if (!detail.can_edit) {
                    loadError = 'Dokumen ini sudah ditandatangani dan tidak dapat diubah.';
                } else {
                    recordId = detail.id;
                    handoverDate = detail.date || todayIso();
                    notes = detail.notes || '';
                    sender = employeeOption(detail.sender);
                    receiver = employeeOption(detail.receiver);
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
                    accessories = (detail.accessories || []).map(fromAccessory);
                }
            }
        } catch (err) {
            loadError = err instanceof Error ? err.message : 'Formulir tidak dapat dimuat.';
        } finally {
            if (!accessories.length) accessories = [newAccessory()];
            loading = false;
        }
    });

    function addAccessory() {
        if (accessories.length >= 50 || !config) return;
        accessories = [...accessories, newAccessory()];
    }

    function removeAccessory(index: number) {
        const line = accessories[index];
        if (!line || line.id || accessories.length <= 1) return;
        accessories = accessories.filter((_, current) => current !== index);
    }

    async function save() {
        error = '';
        if (!asset) {
            error = 'Pilih aset yang akan diserahterimakan.';
            return;
        }
        if (!sender) {
            error = 'Pilih karyawan pengirim.';
            return;
        }
        if (!receiver) {
            error = 'Pilih karyawan penerima.';
            return;
        }
        if (!handoverDate) {
            error = 'Tanggal handover wajib diisi.';
            return;
        }
        const cleaned = accessories
            .filter(
                (line) =>
                    line.id ||
                    line.name.trim() ||
                    line.serial_number.trim() ||
                    line.quantity !== 1,
            )
            .map((line) => ({
                ...(line.id ? { id: line.id } : {}),
                name: line.name.trim(),
                quantity: Number(line.quantity),
                condition: line.condition,
                serial_number: line.serial_number.trim(),
            }));
        if (cleaned.some((line) => !line.name)) {
            error = 'Nama aksesori wajib diisi pada setiap baris.';
            return;
        }
        if (cleaned.some((line) => !line.quantity || line.quantity <= 0)) {
            error = 'Jumlah aksesori harus lebih besar dari nol.';
            return;
        }

        submitting = true;
        const payload = {
            asset_id: asset.id,
            sender_id: sender.id,
            receiver_id: receiver.id,
            handover_date: handoverDate,
            notes: notes.trim(),
            accessories: cleaned,
        };
        try {
            const detail = recordId
                ? await updateRequest('handover', recordId, payload)
                : await createRequest('handover', payload);
            goto(`${base}/requests/${detail.type}/${detail.id}`);
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/forms/handover`);
                return;
            }
            error = err instanceof Error ? err.message : 'Handover gagal disimpan.';
        } finally {
            submitting = false;
        }
    }
</script>

<svelte:head>
    <title>Handover Aset — IT Self Service</title>
</svelte:head>

{#if loading}
    <section class="frame form-loading"><Spinner label="Menyiapkan formulir…" /></section>
{:else if notOfficer}
    <section class="frame empty-page">
        <p class="eyebrow">Khusus IT Officer</p>
        <h1>Akses terbatas</h1>
        <p class="empty-lede">
            Formulir Handover Aset hanya dapat digunakan oleh IT Officer.
        </p>
        <a class="btn btn-secondary" href="{base}/">Kembali ke beranda</a>
    </section>
{:else if loadError}
    <section class="frame empty-page">
        <p class="eyebrow">Handover aset</p>
        <h1>Formulir tidak dapat dibuka</h1>
        <p class="empty-lede">{loadError}</p>
        <a class="btn btn-secondary" href="{base}/requests?scope=all">Lihat antrean</a>
    </section>
{:else}
    <FormShell
        eyebrow="Dokumen IT Officer"
        title={recordId ? 'Ubah Handover Aset' : 'Handover Aset'}
        lede="Catat serah terima aset, aksesori, dan penerima. Tanda tangan dilakukan dari halaman detail setelah draft disimpan."
        submitLabel={recordId ? 'Simpan perubahan' : 'Simpan & buka detail'}
        note="Dokumen disimpan sebagai draft. Stok dan assignment baru diproses setelah tanda tangan dikonfirmasi."
        {submitting}
        {error}
        onSubmit={save}
    >
        <div class="form-block">
            <div class="form-block-head">
                <h2>Pihak serah terima</h2>
                <p>Pilih pengirim dan penerima dari data karyawan.</p>
            </div>
            <div class="field-grid">
                <FieldRow label="Pengirim" forId="handover-sender" required>
                    <SearchSelect
                        id="handover-sender"
                        endpoint="/lookups/employees"
                        placeholder="Cari nama pengirim…"
                        selected={sender}
                        onSelect={(option) => (sender = option)}
                        required
                    />
                </FieldRow>
                <FieldRow label="Penerima" forId="handover-receiver" required>
                    <SearchSelect
                        id="handover-receiver"
                        endpoint="/lookups/employees"
                        placeholder="Cari nama penerima…"
                        selected={receiver}
                        onSelect={(option) => (receiver = option)}
                        required
                    />
                </FieldRow>
            </div>
        </div>

        <div class="form-block">
            <div class="form-block-head">
                <h2>Aset dan tanggal</h2>
                <p>Pilih satu aset yang diserahterimakan.</p>
            </div>
            <div class="field-grid">
                <FieldRow label="Tanggal handover" forId="handover-date" required>
                    <input
                        id="handover-date"
                        class="input"
                        type="date"
                        bind:value={handoverDate}
                        required
                    />
                </FieldRow>
                <FieldRow label="Aset" forId="handover-asset" required>
                    <SearchSelect
                        id="handover-asset"
                        endpoint="/lookups/assets"
                        extra={{ scope: 'all' }}
                        placeholder="Cari nama aset atau asset tag…"
                        selected={asset}
                        onSelect={(option) => (asset = option)}
                        required
                    />
                </FieldRow>
            </div>
            <FieldRow label="Catatan" forId="handover-notes">
                <textarea
                    id="handover-notes"
                    class="input textarea"
                    rows="3"
                    maxlength="5000"
                    bind:value={notes}
                ></textarea>
            </FieldRow>
        </div>

        <div class="form-block">
            <div class="form-block-head form-block-head-inline">
                <div>
                    <h2>Aksesori / perintilan</h2>
                    <p>Opsional. Tambahkan charger, tas, kabel, atau perlengkapan lain.</p>
                </div>
                <button
                    type="button"
                    class="btn btn-secondary btn-sm"
                    on:click={addAccessory}
                    disabled={accessories.length >= 50}
                >
                    <Icon name="plus" size={14} />
                    Tambah aksesori
                </button>
            </div>

            <div class="line-list">
                {#each accessories as line, index (line.key)}
                    <div class="line-card">
                        <div class="line-card-head">
                            <span class="line-index">Aksesori {index + 1}</span>
                            {#if line.id}
                                <span class="line-saved">Tersimpan</span>
                            {:else}
                                <button
                                    type="button"
                                    class="link-button link-danger"
                                    on:click={() => removeAccessory(index)}
                                    disabled={accessories.length <= 1}
                                >
                                    Hapus
                                </button>
                            {/if}
                        </div>
                        <div class="field-grid">
                            <FieldRow label="Nama aksesori" forId={`acc-name-${line.key}`} required>
                                <input
                                    id={`acc-name-${line.key}`}
                                    class="input"
                                    type="text"
                                    maxlength="160"
                                    bind:value={line.name}
                                />
                            </FieldRow>
                            <FieldRow label="Jumlah" forId={`acc-qty-${line.key}`} required>
                                <input
                                    id={`acc-qty-${line.key}`}
                                    class="input"
                                    type="number"
                                    min="0.01"
                                    step="0.01"
                                    bind:value={line.quantity}
                                />
                            </FieldRow>
                        </div>
                        <div class="field-grid">
                            <FieldRow label="Kondisi" forId={`acc-condition-${line.key}`}>
                                <select
                                    id={`acc-condition-${line.key}`}
                                    class="input select"
                                    bind:value={line.condition}
                                >
                                    {#each config?.choices.conditions || [] as option}
                                        <option value={option.value}>{option.label}</option>
                                    {/each}
                                </select>
                            </FieldRow>
                            <FieldRow label="Serial / part number" forId={`acc-serial-${line.key}`}>
                                <input
                                    id={`acc-serial-${line.key}`}
                                    class="input"
                                    type="text"
                                    maxlength="120"
                                    bind:value={line.serial_number}
                                />
                            </FieldRow>
                        </div>
                    </div>
                {/each}
            </div>
        </div>

        <svelte:fragment slot="aside">
            <div class="aside-card">
                <p class="eyebrow">Alur dokumen</p>
                <ol class="flow-list">
                    <li><span>1</span><div><strong>Simpan draft</strong><small>Lengkapi aset dan pihak terkait.</small></div></li>
                    <li><span>2</span><div><strong>Tanda tangan</strong><small>Penerima menandatangani di halaman detail.</small></div></li>
                    <li><span>3</span><div><strong>Aset aktif</strong><small>Assignment dan stok diproses saat konfirmasi.</small></div></li>
                </ol>
            </div>
            <div class="aside-card aside-card-soft">
                <p class="aside-label">Catatan</p>
                <p class="aside-hint">Baris aksesori yang sudah tersimpan tidak dapat dihapus dari portal.</p>
            </div>
        </svelte:fragment>
    </FormShell>
{/if}
