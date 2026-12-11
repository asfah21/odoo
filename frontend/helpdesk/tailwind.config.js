/** @type {import('tailwindcss').Config} */
export default {
    content: ['./src/**/*.{html,js,svelte,ts}'],
    theme: {
        extend: {
            fontFamily: {
                sans: ['Barlow', 'ui-sans-serif', 'system-ui', 'sans-serif'],
                display: ['Barlow Condensed', 'Arial Narrow', 'sans-serif'],
            },
        },
    },
    plugins: [],
};
