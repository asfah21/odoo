<script lang="ts">
    import { onMount, tick } from 'svelte';
    import { goto } from '$app/navigation';
    import { base } from '$app/paths';
    import {
        ApiError,
        createTicket,
        getConfig,
        isEmail,
        isPhone,
        type Category,
        type ContactType,
    } from '$lib/api';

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
            await goto(`${base}/success`);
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
    <title>Buat tiket — IT Helpdesk</title>
</svelte:head>

<section class="shell py-8 sm:py-10">
    <div>
        <nav aria-label="Breadcrumb" class="text-[12.5px] leading-5 text-[var(--muted)]">
            <a href="{base}/" class="hover:text-[var(--text)]">Beranda</a>
            <span class="mx-1.5 text-[var(--line-strong)]" aria-hidden="true">/</span>
            <span class="font-medium text-[var(--text)]">Buat tiket</span>
        </nav>

        <h1 class="mt-2 text-[27px] font-bold leading-tight tracking-[-0.02em] sm:text-[31px]">
            Buat tiket
        </h1>
        <p class="mt-1.5 max-w-[52ch] text-[14px] leading-6 text-[var(--muted)]">
            Isi form singkat. Kami hubungi Anda lewat email atau WhatsApp.
        </p>

        <div class="mt-6 grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_320px]">
            <form class="card p-5 sm:p-6" onsubmit={submit} novalidate>
                <div class="space-y-5">
                    <div>
                        <label class="field-label" for="name">Nama</label>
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

                    <div>
                        <span class="field-label" id="contact-type-label">Kontak</span>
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

                        <label class="field-label mt-3" for="contact">
                            {contactType === 'email' ? 'Alamat email' : 'Nomor WhatsApp'}
                        </label>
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

                    <div>
                        <div class="flex items-end justify-between gap-3">
                            <label class="field-label" for="message">Apa yang terjadi?</label>
                            <span
                                id="message-count"
                                class="tnum mb-1.5 text-[11.5px] leading-4 text-[var(--muted)]"
                                aria-hidden="true"
                            >
                                {message.length}/{limits.message_max}
                            </span>
                        </div>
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
                                Sebutkan perangkat dan lokasi kalau perlu.
                            </p>
                        {/if}
                    </div>

                    <details class="group rounded-[8px] border border-[var(--line)] bg-[var(--surface-soft)]">
                        <summary
                            class="flex cursor-pointer list-none items-center justify-between gap-3 px-4 py-3 text-[13px] font-semibold [&::-webkit-details-marker]:hidden"
                        >
                            <span>
                                Detail tambahan
                                <span class="ml-1.5 text-[12px] font-normal text-[var(--muted)]"
                                    >opsional</span
                                >
                            </span>
                            <svg
                                class="h-4 w-4 shrink-0 text-[var(--muted)] transition-transform group-open:rotate-180"
                                viewBox="0 0 24 24"
                                fill="none"
                                stroke="currentColor"
                                stroke-width="2"
                                stroke-linecap="round"
                                stroke-linejoin="round"
                                aria-hidden="true"
                            >
                                <path d="m6 9 6 6 6-6" />
                            </svg>
                        </summary>

                        <div class="space-y-4 border-t border-[var(--line)] px-4 py-4">
                            <div>
                                <p class="field-label" id="category-label">Kategori</p>
                                <div
                                    class="grid gap-2 sm:grid-cols-2"
                                    role="group"
                                    aria-labelledby="category-label"
                                >
                                    {#each categories as item}
                                        <label
                                            class="option-card"
                                            data-checked={category === item.code}
                                        >
                                            <input
                                                type="radio"
                                                name="category"
                                                value={item.code}
                                                bind:group={category}
                                                class="sr-only"
                                            />
                                            <span class="radio-dot mt-0.5" aria-hidden="true"></span>
                                            <span>{item.name}</span>
                                        </label>
                                    {/each}
                                </div>
                            </div>

                            <div class="grid gap-4 sm:grid-cols-2">
                                <div>
                                    <label class="field-label" for="location">Lokasi</label>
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
                                <div>
                                    <label class="field-label" for="asset-tag">Kode aset</label>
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
                        <div id="form-error" class="alert-error" role="alert" tabindex="-1">
                            {formError}
                        </div>
                    {/if}

                    <div
                        class="flex flex-col gap-3 border-t border-[var(--line)] pt-5 sm:flex-row-reverse sm:items-center sm:justify-between"
                    >
                        <button
                            type="submit"
                            class="btn btn-primary w-full sm:w-auto"
                            disabled={submitting}
                        >
                            {#if submitting}
                                <svg
                                    class="h-4 w-4 animate-spin"
                                    viewBox="0 0 24 24"
                                    fill="none"
                                    aria-hidden="true"
                                >
                                    <circle
                                        cx="12"
                                        cy="12"
                                        r="9"
                                        stroke="currentColor"
                                        stroke-width="2.5"
                                        opacity="0.35"
                                    />
                                    <path
                                        d="M21 12a9 9 0 0 0-9-9"
                                        stroke="currentColor"
                                        stroke-width="2.5"
                                        stroke-linecap="round"
                                    />
                                </svg>
                                Mengirim…
                            {:else}
                                Kirim tiket
                            {/if}
                        </button>
                        <p class="text-[12px] leading-5 text-[var(--muted)]">
                            Data dipakai untuk menangani tiket ini.
                        </p>
                    </div>
                </div>
            </form>

            <aside class="space-y-4 lg:sticky lg:top-24">
                <div class="card card-pad">
                    <h2 class="text-[14px] font-bold">Yang perlu disiapkan</h2>
                    <ul class="mt-3 space-y-3">
                        {#each ['Nama lengkap.', 'Email atau WhatsApp yang aktif.', 'Cerita singkat masalahnya, sejak kapan.'] as item}
                            <li class="flex gap-2.5 text-[13px] leading-5">
                                <svg
                                    class="mt-0.5 h-4 w-4 shrink-0 text-[var(--primary)]"
                                    viewBox="0 0 24 24"
                                    fill="none"
                                    stroke="currentColor"
                                    stroke-width="2.5"
                                    stroke-linecap="round"
                                    stroke-linejoin="round"
                                    aria-hidden="true"
                                >
                                    <path d="m5 12 4 4L19 6" />
                                </svg>
                                <span>{item}</span>
                            </li>
                        {/each}
                    </ul>
                </div>

                <p
                    class="rounded-[10px] bg-[var(--primary-soft)] px-4 py-3 text-[12.5px] leading-5 text-[#2f4a2b]"
                >
                    Tim IT membalas pada jam kerja. Nomor tiket dan link tracking langsung terbit.
                </p>
            </aside>
        </div>
    </div>
</section>
