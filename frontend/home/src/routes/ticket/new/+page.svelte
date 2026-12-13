<script lang="ts">
    import { onMount, tick } from 'svelte';
    import { goto } from '$app/navigation';
    import { base } from '$app/paths';
    import PageHeader from '$lib/components/PageHeader.svelte';
    import {
        ApiError,
        createTicket,
        getConfig,
        isEmail,
        isPhone,
        type Category,
        type ContactType,
    } from '$lib/ticket-api';

    let name = '';
    let contactType: ContactType = 'email';
    let contact = '';
    let message = '';
    let category = 'other';
    let location = '';
    let assetTag = '';
    let website = '';
    let categories: Category[] = [{ code: 'other', name: 'Lainnya' }];
    let limits = { name_max: 80, contact_max: 120, message_min: 10, message_max: 5000 };
    let errors: Record<string, string> = {};
    let formError = '';
    let submitting = false;
    let startedAt = 0;

    $: contactPlaceholder = contactType === 'email' ? 'nama@perusahaan.com' : '08xxxxxxxxxx';

    onMount(() => {
        startedAt = Date.now();
        void (async () => {
            try {
                const config = await getConfig();
                if (config.categories?.length) {
                    categories = config.categories;
                    if (!categories.some((item) => item.code === category)) {
                        category = categories[0].code;
                    }
                }
                if (config.limits) limits = config.limits;
            } catch {
                // The form still works with the local fallback category.
            }
        })();
    });

    function validate(): boolean {
        const next: Record<string, string> = {};

        if (name.trim().length < 2) {
            next.name = 'Isi nama minimal 2 karakter.';
        }
        if (contactType === 'email' && !isEmail(contact)) {
            next.contact = 'Email belum valid. Contoh: nama@perusahaan.com';
        }
        if (contactType === 'whatsapp' && !isPhone(contact)) {
            next.contact = 'Nomor WhatsApp belum valid. Contoh: 081234567890';
        }
        if (message.trim().length < limits.message_min) {
            next.message = `Tulis minimal ${limits.message_min} karakter.`;
        }

        errors = next;
        formError = '';

        const firstInvalid = Object.keys(next)[0];
        if (firstInvalid) {
            document.getElementById(firstInvalid)?.focus();
            return false;
        }
        return true;
    }

    async function submit(event: SubmitEvent) {
        event.preventDefault();
        if (submitting) return;
        if (!validate()) return;
        if (website) return;

        submitting = true;
        try {
            const result = await createTicket({
                name: name.trim(),
                contact: contact.trim(),
                contact_type: contactType,
                message: message.trim(),
                category,
                location: location.trim() || undefined,
                asset_tag: assetTag.trim() || undefined,
                website,
                form_started_at: startedAt || Date.now(),
            });
            sessionStorage.setItem('helpdesk:last-ticket', JSON.stringify(result));
            await goto(`${base}/ticket/success`);
        } catch (err) {
            formError =
                err instanceof ApiError
                    ? err.message
                    : 'Tiket belum bisa dikirim. Coba lagi sebentar lagi.';
            await tick();
            document.getElementById('form-error')?.focus();
        } finally {
            submitting = false;
        }
    }
</script>

<svelte:head>
    <title>Buat tiket · IT Self Service</title>
</svelte:head>

<PageHeader
    title="Buat tiket"
    lede="Isi form singkat. Kami hubungi Anda lewat email atau WhatsApp."
    crumbs={[
        { label: 'Beranda', href: `${base}/` },
        { label: 'Tiket IT', href: `${base}/ticket` },
        { label: 'Buat tiket' },
    ]}
/>

<section class="form-page ticket-form-page">
    <div class="frame form-layout">
        <form class="form-sheet" onsubmit={submit} novalidate>
            <div class="form-sheet-head">
                <p class="form-sheet-note">
                    Kolom bertanda <span class="required-mark">*</span> wajib diisi.
                </p>
            </div>

            <section class="form-section" aria-labelledby="about-heading">
                <div class="form-section-head">
                    <h2 id="about-heading">Tentang Anda</h2>
                    <p class="form-section-note">Untuk balasan tim IT.</p>
                </div>

                <div class="field-row">
                    <div class="field-row-label">
                        <label class="field-label" for="name">
                            Nama <span class="required-mark" aria-hidden="true">*</span>
                        </label>
                    </div>
                    <div class="field-row-control">
                        <input
                            id="name"
                            name="name"
                            class="input"
                            bind:value={name}
                            maxlength={limits.name_max}
                            autocomplete="name"
                            placeholder="Nama lengkap"
                            aria-invalid={errors.name ? 'true' : undefined}
                            aria-describedby={errors.name ? 'name-error' : undefined}
                            required
                        />
                        {#if errors.name}
                            <p id="name-error" class="field-error">{errors.name}</p>
                        {/if}
                    </div>
                </div>

                <div class="field-row">
                    <div class="field-row-label">
                        <label class="field-label" for="contact">
                            Kontak <span class="required-mark" aria-hidden="true">*</span>
                        </label>
                        <p class="row-hint">Pilih salah satu.</p>
                    </div>
                    <div class="field-row-control">
                        <span class="sr-only" id="contact-type-label">Jenis kontak</span>
                        <div class="seg" role="group" aria-labelledby="contact-type-label">
                            <label class="seg-option" data-checked={contactType === 'email'}>
                                <input
                                    type="radio"
                                    name="contact_type"
                                    value="email"
                                    bind:group={contactType}
                                    class="sr-only"
                                />
                                Email
                            </label>
                            <label class="seg-option" data-checked={contactType === 'whatsapp'}>
                                <input
                                    type="radio"
                                    name="contact_type"
                                    value="whatsapp"
                                    bind:group={contactType}
                                    class="sr-only"
                                />
                                WhatsApp
                            </label>
                        </div>

                        <input
                            id="contact"
                            name="contact"
                            class="input"
                            type={contactType === 'email' ? 'email' : 'tel'}
                            inputmode={contactType === 'email' ? 'email' : 'tel'}
                            autocomplete={contactType === 'email' ? 'email' : 'tel'}
                            spellcheck="false"
                            bind:value={contact}
                            maxlength={limits.contact_max}
                            placeholder={contactPlaceholder}
                            aria-invalid={errors.contact ? 'true' : undefined}
                            aria-describedby={errors.contact ? 'contact-error' : 'contact-hint'}
                            required
                        />
                        {#if errors.contact}
                            <p id="contact-error" class="field-error">{errors.contact}</p>
                        {:else}
                            <p id="contact-hint" class="field-hint">
                                Kami kirim nomor tiket ke kontak ini.
                            </p>
                        {/if}
                    </div>
                </div>
            </section>

            <section class="form-section" aria-labelledby="problem-heading">
                <div class="form-section-head">
                    <h2 id="problem-heading">Masalahnya</h2>
                    <p class="form-section-note">Tulis apa adanya. Tidak perlu istilah teknis.</p>
                </div>

                <div class="field-row">
                    <div class="field-row-label">
                        <label class="field-label" for="message">
                            Apa yang terjadi?
                            <span class="required-mark" aria-hidden="true">*</span>
                        </label>
                        <p class="row-hint">Sebutkan perangkat dan lokasi kalau perlu.</p>
                    </div>
                    <div class="field-row-control">
                        <p class="char-count" aria-hidden="true">
                            {message.length}/{limits.message_max}
                        </p>
                        <textarea
                            id="message"
                            name="message"
                            class="input"
                            bind:value={message}
                            maxlength={limits.message_max}
                            placeholder="Contoh: laptop tidak bisa konek WiFi kantor sejak pagi."
                            aria-invalid={errors.message ? 'true' : undefined}
                            aria-describedby={errors.message
                                ? 'message-error'
                                : 'message-hint'}
                            required
                        ></textarea>
                        {#if errors.message}
                            <p id="message-error" class="field-error">{errors.message}</p>
                        {:else}
                            <p id="message-hint" class="field-hint">
                                Semakin jelas ceritanya, semakin cepat kami bantu.
                            </p>
                        {/if}
                    </div>
                </div>

                <details class="detail-box">
                    <summary>
                        <span>
                            Detail tambahan
                            <span class="optional">Opsional</span>
                        </span>
                        <span class="plus-mark" aria-hidden="true"></span>
                    </summary>

                    <div class="detail-box-body">
                        <div class="field-row">
                            <div class="field-row-label">
                                <p class="field-label" id="category-label">Kategori</p>
                                <p class="row-hint">Pilih yang paling dekat.</p>
                            </div>
                            <div class="field-row-control">
                                <div
                                    class="choice-grid"
                                    role="group"
                                    aria-labelledby="category-label"
                                >
                                    {#each categories as item}
                                        <label
                                            class="choice"
                                            data-checked={category === item.code}
                                        >
                                            <input
                                                type="radio"
                                                name="category"
                                                value={item.code}
                                                bind:group={category}
                                                class="sr-only"
                                            />
                                            <span class="radio-dot" aria-hidden="true"></span>
                                            <span>{item.name}</span>
                                        </label>
                                    {/each}
                                </div>
                            </div>
                        </div>

                        <div class="field-row">
                            <div class="field-row-label">
                                <label class="field-label" for="location">Lokasi</label>
                            </div>
                            <div class="field-row-control">
                                <input
                                    id="location"
                                    name="location"
                                    class="input"
                                    autocomplete="off"
                                    spellcheck="false"
                                    bind:value={location}
                                    maxlength="120"
                                    placeholder="Contoh: Lantai 2, ruang meeting"
                                />
                            </div>
                        </div>

                        <div class="field-row">
                            <div class="field-row-label">
                                <label class="field-label" for="asset-tag">Kode aset</label>
                            </div>
                            <div class="field-row-control">
                                <input
                                    id="asset-tag"
                                    name="asset_tag"
                                    class="input tnum"
                                    autocomplete="off"
                                    spellcheck="false"
                                    bind:value={assetTag}
                                    maxlength="80"
                                    placeholder="Contoh: GSI-LAP-001"
                                />
                            </div>
                        </div>
                    </div>
                </details>

                <div class="hp" aria-hidden="true">
                    <label for="website">Website</label>
                    <input
                        id="website"
                        name="website"
                        bind:value={website}
                        tabindex="-1"
                        autocomplete="off"
                    />
                </div>

                {#if formError}
                    <div id="form-error" class="alert alert-error" role="alert" tabindex="-1">
                        {formError}
                    </div>
                {/if}

                <div class="form-actions">
                    <p class="form-actions-note">
                        Data dipakai untuk menangani tiket ini.
                    </p>
                    <button
                        type="submit"
                        class="btn btn-primary"
                        disabled={submitting}
                        aria-busy={submitting}
                    >
                        {submitting ? 'Mengirim…' : 'Kirim tiket'}
                    </button>
                </div>
            </section>
        </form>

        <aside class="form-aside" aria-label="Informasi layanan">
            <div class="aside-card">
                <h2 class="aside-title">Jam layanan</h2>
                <p>
                    Tim IT membalas pada jam kerja. Di luar jam kerja, tiket tetap masuk.
                </p>
            </div>
            <div class="aside-card">
                <h2 class="aside-title">Kalau mendesak</h2>
                <p>Hubungi tim IT lewat nomor kantor. Tiket tetap berguna untuk catatan.</p>
            </div>
        </aside>
    </div>
</section>
