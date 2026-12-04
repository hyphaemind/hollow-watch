import type { StorybookConfig } from '@storybook/sveltekit';

const config: StorybookConfig = {
	stories: ['../src/**/*.stories.@(ts|svelte)'],
	addons: ['@storybook/addon-svelte-csf'],
	framework: { name: '@storybook/sveltekit', options: {} },
	staticDirs: ['../static'],
	core: { disableTelemetry: true },
};

export default config;
