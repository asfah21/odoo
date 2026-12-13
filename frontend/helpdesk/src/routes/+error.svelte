<script lang="ts">
    import { page } from '$app/stores';
    import { base } from '$app/paths';

    $: isNotFound = $page.status === 404;
</script>

<svelte:head>
    <title>{isNotFound ? 'Halaman tidak ditemukan' : 'Terjadi kesalahan'} · IT Helpdesk</title>
</svelte:head>

<div class="frame">
    <div class="error-page">
        <p class="error-code">{$page.status}</p>
        <h1>{isNotFound ? 'Halaman tidak ditemukan' : 'Halaman gagal dimuat'}</h1>
        <p>
            {isNotFound
                ? 'Linknya mungkin salah atau halaman sudah dipindah.'
                : 'Coba muat ulang sebentar lagi.'}
        </p>
        <div class="empty-actions">
            <a href="{base}/" class="btn btn-primary">Ke beranda</a>
            <a href="{base}/track" class="btn btn-secondary">Lacak tiket</a>
        </div>
    </div>
</div>
