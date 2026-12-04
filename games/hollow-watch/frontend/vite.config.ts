import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

export default defineConfig(({ mode }) => ({
	plugins: [sveltekit()],
	build: {
		sourcemap: mode === 'development',
		assetsInlineLimit: 0,
		chunkSizeWarningLimit: 2048,
	},
	define: {
		// Local/fixture transports are only reachable in development builds.
		__STUDIO_DEV__: JSON.stringify(mode === 'development'),
		// `studio demo`: play-money build backed by sampled books (never a release build).
		__STUDIO_DEMO__: JSON.stringify(mode === 'demo'),
	},
	test: {
		include: ['tests/**/*.test.ts'],
		environment: 'node',
	},
}));
