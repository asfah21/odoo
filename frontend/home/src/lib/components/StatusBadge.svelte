<script lang="ts">
    export let code = 'closed';
    export let label = '';

    $: statusCode = code || 'closed';
    $: text = label || code.replace(/_/g, ' ');
</script>

<span class="status" data-code={statusCode}>
    <span class="status-dot" aria-hidden="true"></span>
    {text}
</span>
