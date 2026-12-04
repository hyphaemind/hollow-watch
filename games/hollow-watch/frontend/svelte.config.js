import adapter from '@sveltejs/adapter-static';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';

// `studio perf` builds a development-mode copy elsewhere; release builds always use ./build.
const buildDir = process.env.STUDIO_BUILD_DIR || 'build';

/**
 * Static build for Stake Engine: index.html at the root, relative asset paths, JS/CSS inlined
 * (same output strategy as the web-sdk's config-svelte), no server code.
 */
export default {
	preprocess: vitePreprocess(),
	kit: {
		adapter: adapter({ pages: buildDir, assets: buildDir, fallback: undefined, precompress: false, strict: true }),
		paths: { relative: true },
		output: { bundleStrategy: 'inline' },
		appDir: 'app',
		version: { pollInterval: 0 },
	},
};
