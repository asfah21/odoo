<script lang="ts">
    export let statusCode = '';

    const steps = ['Diterima', 'Ditugaskan', 'Ditangani', 'Selesai'];

    const stages: Record<string, number> = {
        new: 0,
        assigned: 1,
        in_progress: 2,
        pending: 2,
        resolved: 3,
        closed: 3,
    };

    $: stage = stages[statusCode] ?? 0;
    $: finished = statusCode === 'resolved' || statusCode === 'closed';
    $: waiting = statusCode === 'pending';
</script>

<ol class="status-rail" aria-label="Tahap tiket">
    {#each steps as step, index}
        <li
            class="rail-step"
            class:is-done={finished || index < stage}
            class:is-current={!finished && index === stage}
            class:is-waiting={waiting && index === stage}
            aria-current={!finished && index === stage ? 'step' : undefined}
        >
            <span class="rail-name">{step}</span>
        </li>
    {/each}
</ol>
