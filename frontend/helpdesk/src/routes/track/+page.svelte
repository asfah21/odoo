<script lang="ts">
    import { base } from '$app/paths';
    import LookupForm from '$lib/components/LookupForm.svelte';
</script>

<svelte:head>
    <title>Lacak tiket — IT Helpdesk</title>
</svelte:head>

<section class="page-head">
    <div class="frame">
        <nav class="crumbs" aria-label="Breadcrumb">
            <a href="{base}/">Beranda</a>
            <span class="sep" aria-hidden="true">/</span>
            <span>Lacak tiket</span>
        </nav>
        <h1>Lacak tiket</h1>
        <p class="page-head-lede">
            Masukkan nomor tiket dan kontak yang dipakai saat melapor.
        </p>
    </div>
</section>

<section class="form-page">
    <div class="frame form-layout">
        <div class="form-sheet">
            <section class="form-section" aria-labelledby="lookup-heading">
                <div class="form-section-head">
                    <h2 id="lookup-heading">Data tiket</h2>
                    <p class="form-section-note">Pakai data yang sama seperti saat melapor.</p>
                </div>

                <LookupForm wide />
            </section>
        </div>

        <aside class="form-aside" aria-label="Bantuan pelacakan">
            <div class="aside-block">
                <h2 class="aside-title">Lupa nomor tiket?</h2>
                <ul class="aside-list">
                    <li>Nomor tiket ada di email konfirmasi.</li>
                    <li>Pakai kontak yang sama seperti saat melapor.</li>
                    <li>Link dari email bisa dibuka langsung.</li>
                </ul>
            </div>

            <div class="aside-block">
                <h2 class="aside-title">Belum pernah lapor?</h2>
                <p>Buat tiket baru. Tim IT akan menindaklanjuti.</p>
                <a class="text-link" href="{base}/new">Buat tiket</a>
            </div>
        </aside>
    </div>
</section>
