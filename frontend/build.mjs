import { readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
const require = createRequire(import.meta.url);
// Optional override is for offline build environments with Tailwind already installed.
const modulePath = process.env.TAILWIND_MODULE_PATH || require.resolve('tailwindcss');
const { compile } = require(modulePath);
const themePath = process.env.TAILWIND_THEME_PATH || require.resolve('tailwindcss/theme.css');
const theme = await readFile(themePath, 'utf8');
const source = await readFile(new URL('./styles.css', import.meta.url), 'utf8');
const compiler = await compile(`${theme}\n${source}`);
const css = compiler.build([]);
await writeFile(new URL('../static/styles.css', import.meta.url), css);
console.log('Compiled Tailwind CSS into static/styles.css');
