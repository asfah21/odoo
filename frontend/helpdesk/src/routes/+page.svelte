<script lang="ts">
    import { base } from '$app/paths';
    import LookupForm from '$lib/components/LookupForm.svelte';

    const steps = [
        { title: 'Kirim tiket', text: 'Isi nama, kontak, dan cerita singkat.' },
        { title: 'Tim IT menindaklanjuti', text: 'Kami hubungi lewat email atau WhatsApp.' },
        { title: 'Pantau status', text: 'Buka link tracking kapan saja.' },
    ];
</script>

<svelte:head>
    <title>Bantuan IT — GSI</title>
</svelte:head>

<section class="frame hd-home">
    <div class="hd-home-copy">
        <h1>Butuh bantuan IT?</h1>
        <p class="hd-lede">
            Buat tiket tanpa akun. Tim IT akan menindaklanjuti lewat email atau WhatsApp.
        </p>
        <div class="hd-actions">
            <a href="{base}/new" class="btn btn-primary btn-lg">Buat tiket</a>
            <a href="{base}/track" class="btn btn-secondary btn-lg">Lacak tiket</a>
        </div>
    </div>

    <aside class="hd-lookup" aria-labelledby="lookup-title">
        <h2 id="lookup-title">Cek status tiket</h2>
        <p>Masukkan nomor tiket dan kontak yang dipakai saat melapor.</p>
        <LookupForm />
    </aside>
</section>

<section class="frame hd-steps" aria-labelledby="steps-title">
    <h2 id="steps-title">Cara kerjanya</h2>
    <ol class="hd-steps-list">
        {#each steps as step}
            <li class="hd-step">
                <h3>{step.title}</h3>
                <p>{step.text}</p>
            </li>
        {/each}
    </ol>
</section>
