<script lang="ts">
    export let code = '';
    export let label = '';

    const styles: Record<string, string> = {
        new: 'border-sky-200 bg-sky-50 text-sky-700',
        assigned: 'border-indigo-200 bg-indigo-50 text-indigo-700',
        in_progress: 'border-amber-200 bg-amber-50 text-amber-700',
        pending: 'border-orange-200 bg-orange-50 text-orange-700',
        resolved: 'border-emerald-200 bg-emerald-50 text-emerald-700',
        closed: 'border-slate-200 bg-slate-100 text-slate-600',
        cancelled: 'border-rose-200 bg-rose-50 text-rose-700',
    };

    $: badgeClass = styles[code] || 'border-slate-200 bg-slate-100 text-slate-600';
    $: text = label || code.replace(/_/g, ' ');
</script>

<span class="inline-flex items-center rounded-full border px-3 py-1 text-xs font-bold {badgeClass}">
    {text}
</span>
