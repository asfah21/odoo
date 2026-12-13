<script lang="ts">
    import { page } from '$app/stores';
    import { base } from '$app/paths';

    $: isNotFound = $page.status === 404;
</script>

<svelte:head>
    <title>{isNotFound ? 'Halaman tidak ditemukan' : 'Terjadi kesalahan'} · IT Self Service</title>
</svelte:head>

<section class="frame empty-page">
    <p class="error-code">{$page.status}</p>
    <h1>{isNotFound ? 'Halaman tidak ditemukan' : 'Halaman gagal dimuat'}</h1>
    <p class="empty-lede">
        {isNotFound
            ? 'Alamat ini mungkin sudah berubah atau tidak tersedia.'
            : 'Coba muat ulang halaman. Jika masih gagal, hubungi IT.'}
    </p>
    <div class="empty-actions">
        <a class="btn btn-primary" href="{base}/">Kembali ke beranda</a>
        <a class="btn btn-secondary" href="{base}/ticket">Buka tiket IT</a>
    </div>
</section>
