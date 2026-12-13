<script lang="ts">
    import '$lib/login.css';
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { page } from '$app/stores';
    import { goto } from '$app/navigation';
    import Icon from '$lib/components/Icon.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import { loadSession } from '$lib/session';

    const errorMessages: Record<string, string> = {
        invalid: 'Email atau password salah.',
        db: 'Database tidak ditemukan.',
        error: 'Login gagal. Coba lagi.',
    };

    let loading = true;
    let submitting = false;
    let showPassword = false;
    let error = '';
    let csrfToken = '';
    let db = '';
    let target = '/ui/home';

    function safeTarget(value: string | null): string {
        if (value && value.startsWith('/ui/home') && !value.startsWith('/ui/home/login')) {
            return value;
        }
        return '/ui/home';
    }

    onMount(async () => {
        target = safeTarget($page.url.searchParams.get('redirect'));
        const state = await loadSession();
        if (state.authenticated) {
            goto(target);
            return;
        }

        const queryError = $page.url.searchParams.get('error');
        if (queryError) {
            error = errorMessages[queryError] || 'Login gagal. Coba lagi.';
        }
        if (state.error && !error) {
            error = state.error;
        }

        csrfToken = state.csrf_token || '';
        db = state.db || '';
        if (!csrfToken && !error) {
            error = 'Sesi login gagal dimuat. Muat ulang halaman.';
        }
        loading = false;
    });
</script>

<svelte:head>
    <title>Masuk — IT Self Service</title>
</svelte:head>

<div class="login-page">
    <div class="login-shell">
        <a class="login-brand" href="{base}/" aria-label="Kembali ke portal">
            <span class="login-brand-mark" aria-hidden="true">IT</span>
            <span class="login-brand-name">IT Self Service</span>
        </a>

        <div class="login-card">
            <div class="login-card-head">
                <h1>Masuk</h1>
                <p>Gunakan akun Odoo.</p>
            </div>

            {#if loading}
                <div class="login-loading"><Spinner label="Memuat…" /></div>
            {:else}
                {#if error}
                    <div class="login-alert" id="login-error" role="alert">
                        <Icon name="alert" size={17} />
                        <span>{error}</span>
                    </div>
                {/if}

                <form
                    class="login-form"
                    method="post"
                    action="/ui/api/home/login"
                    autocomplete="on"
                    aria-describedby={error ? 'login-error' : undefined}
                    on:submit={() => (submitting = true)}
                >
                    <input type="hidden" name="csrf_token" value={csrfToken} />
                    <input type="hidden" name="db" value={db} />
                    <input type="hidden" name="redirect" value={target} />
                    <input type="hidden" name="type" value="password" />

                    <div class="login-field">
                        <label for="login">Email / Username</label>
                        <input
                            id="login"
                            class="login-input"
                            type="text"
                            name="login"
                            placeholder="Email atau username"
                            autocomplete="username"
                            autocapitalize="off"
                            required
                        />
                    </div>

                    <div class="login-field">
                        <label for="password">Password</label>
                        <div class="login-input-wrap">
                            <input
                                id="password"
                                class="login-input"
                                type={showPassword ? 'text' : 'password'}
                                name="password"
                                placeholder="Masukkan password"
                                autocomplete="current-password"
                                required
                                maxlength="4096"
                            />
                            <button
                                type="button"
                                class="login-toggle"
                                aria-label={showPassword
                                    ? 'Sembunyikan password'
                                    : 'Tampilkan password'}
                                aria-pressed={showPassword}
                                aria-controls="password"
                                title={showPassword
                                    ? 'Sembunyikan password'
                                    : 'Tampilkan password'}
                                on:click={() => (showPassword = !showPassword)}
                            >
                                <Icon name={showPassword ? 'eye-off' : 'eye'} size={18} />
                            </button>
                        </div>
                    </div>

                    <button
                        type="submit"
                        class="login-submit"
                        disabled={loading || !csrfToken || submitting}
                    >
                        {submitting ? 'Memproses…' : 'Masuk'}
                    </button>
                </form>

                <div class="login-links">
                    <a href="{base}/">Kembali ke portal</a>
                </div>
            {/if}
        </div>

        <p class="login-help">
            Butuh bantuan? <a href="/ui/ticket/new">Buat tiket</a>
        </p>
    </div>
</div>
