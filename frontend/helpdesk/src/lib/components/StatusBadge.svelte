<script lang="ts">
    export let code = '';
    export let label = '';

    const styles: Record<string, string> = {
        new: 'border-[#b9cfe6] bg-[#eef4fb] text-[#1f5a96]',
        assigned: 'border-[#c3c9e6] bg-[#f0f1fa] text-[#3b4a9c]',
        in_progress: 'border-[#e6cfae] bg-[#fbf4e8] text-[#8a5a12]',
        pending: 'border-[#e8c9ad] bg-[#fcf2e8] text-[#95521c]',
        resolved: 'border-[#bcd6c6] bg-[var(--ok-soft)] text-[var(--ok)]',
        closed: 'border-[var(--rule)] bg-[#f1f1ec] text-[#5a646d]',
        cancelled: 'border-[#e2c2bc] bg-[var(--danger-soft)] text-[var(--danger)]',
    };

    $: badgeClass = styles[code] || 'border-[var(--rule)] bg-[#f1f1ec] text-[#5a646d]';
    $: text = label || code.replace(/_/g, ' ');
</script>

<span class="status {badgeClass}">
    <span class="status-dot" aria-hidden="true"></span>
    {text}
</span>
