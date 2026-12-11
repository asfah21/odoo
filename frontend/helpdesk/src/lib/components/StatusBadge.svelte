<script lang="ts">
    export let code = '';
    export let label = '';

    const styles: Record<string, string> = {
        new: 'bg-[#eaf1fd] text-[#1d4ed8]',
        assigned: 'bg-[#eef0fd] text-[#4f46b8]',
        in_progress: 'bg-[#fff4e0] text-[#8a5200]',
        pending: 'bg-[#fdeee4] text-[#a1541b]',
        resolved: 'bg-[#eaf4e7] text-[#2f6b2a]',
        closed: 'bg-[#eef2f7] text-[#52627a]',
        cancelled: 'bg-[#fdecea] text-[#b42318]',
    };

    $: badgeClass = styles[code] || styles.closed;
    $: text = label || code.replace(/_/g, ' ');
</script>

<span class="status {badgeClass}">
    <span class="status-dot" aria-hidden="true"></span>
    {text}
</span>
