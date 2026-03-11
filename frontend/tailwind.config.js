/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    darkMode: 'class',
    theme: {
        extend: {
            colors: {
                bg: {
                    main: '#0E161B',
                    card: '#131E24',
                },
                primary: '#13A4EC',
                border: {
                    subtle: '#1C2D37',
                },
                text: {
                    muted: '#829AB1',
                }
            },
            fontFamily: {
                sans: ['Inter', 'system-ui', 'sans-serif'],
            }
        },
    },
    plugins: [],
}
