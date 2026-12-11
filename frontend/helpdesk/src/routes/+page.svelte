<script lang="ts">
    import { base } from '$app/paths';
    import LookupForm from '$lib/components/LookupForm.svelte';

    const steps = [
        { title: 'Kirim laporan', text: 'Isi form singkat.' },
        { title: 'Tim IT menindaklanjuti', text: 'Kami hubungi Anda kalau perlu detail.' },
        { title: 'Pantau status', text: 'Buka link tracking kapan saja.' },
    ];
</script>

<svelte:head>
    <title>IT Helpdesk GSI</title>
</svelte:head>

<section class="home-split">
    <div class="home-copy">
        <div class="home-copy-inner">
            <h1 class="home-title">Ada masalah<br />IT?</h1>
            <p class="home-lede">
                Ceritakan kendalanya. Tim IT akan menindaklanjuti lewat email atau WhatsApp.
            </p>

            <div class="home-actions">
                <a href="{base}/new" class="btn btn-mint btn-lg">Buat tiket</a>
            </div>
            <p class="home-note">Tanpa akun. Cukup nama, kontak, dan cerita singkat.</p>

            <dl class="home-meta">
                <div>
                    <dt>Layanan</dt>
                    <dd>Internal GSI</dd>
                </div>
                <div>
                    <dt>Respons</dt>
                    <dd>Pada jam kerja</dd>
                </div>
            </dl>
        </div>
    </div>

    <div class="home-lookup">
        <div class="home-lookup-inner">
            <h2 class="lookup-heading">Sudah pernah lapor?</h2>
            <p class="lookup-lede">
                Masukkan nomor tiket dan kontak yang Anda pakai.
            </p>

            <LookupForm />

            <p class="lookup-note">Nomor tiket ada di email konfirmasi.</p>
        </div>
    </div>
</section>

<section class="how">
    <div class="frame how-inner">
        <h2>Cara kerjanya</h2>

        <ol class="route">
            {#each steps as step}
                <li class="route-step">
                    <h3>{step.title}</h3>
                    <p>{step.text}</p>
                </li>
            {/each}
        </ol>
    </div>
</section>
