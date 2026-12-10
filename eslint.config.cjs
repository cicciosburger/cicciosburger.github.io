const browserGlobals = require('./eslint.globals.cjs');

module.exports = [
    {
        files: ['script.js', 'translations.js'],
        languageOptions: {
            ecmaVersion: 2022,
            sourceType: 'script',
            globals: browserGlobals
        },
        rules: {
            'no-undef': 'error'
        }
    }
];
