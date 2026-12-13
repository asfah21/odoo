<script lang="ts">
    import { base } from '$app/paths';
    import LookupForm from '$lib/components/ticket/LookupForm.svelte';

    const steps = [
        { title: 'Kirim tiket', text: 'Isi nama, kontak, dan cerita singkat.' },
        { title: 'Tim IT menindaklanjuti', text: 'Kami hubungi lewat email atau WhatsApp.' },
        { title: 'Pantau status', text: 'Buka link status kapan saja.' },
    ];
</script>

<svelte:head>
    <title>Tiket IT · IT Self Service</title>
</svelte:head>

<div class="hd-hero">
    <section class="frame hd-home">
        <div class="hd-home-copy">
            <h1>Butuh bantuan IT?</h1>
            <p class="hd-lede">
                Buat tiket tanpa akun. Tim IT akan menindaklanjuti lewat email atau WhatsApp.
            </p>
            <div class="hd-actions">
                <a href="{base}/ticket/new" class="btn btn-primary">Buat tiket</a>
                <a href="{base}/ticket/track" class="btn btn-secondary">Lacak tiket</a>
            </div>
        </div>

        <aside class="hd-lookup" aria-labelledby="lookup-title">
            <h2 id="lookup-title">Cek status tiket</h2>
            <p>Masukkan nomor tiket dan kontak yang dipakai saat melapor.</p>
            <LookupForm />
        </aside>
    </section>
</div>

<section class="frame hd-steps" aria-labelledby="steps-title">
    <h2 id="steps-title">Cara kerjanya</h2>
    <ol class="hd-steps-list">
        {#each steps as step, index}
            <li class="hd-step">
                <span class="hd-step-number" aria-hidden="true">{index + 1}</span>
                <h3>{step.title}</h3>
                <p>{step.text}</p>
            </li>
        {/each}
    </ol>
</section>
