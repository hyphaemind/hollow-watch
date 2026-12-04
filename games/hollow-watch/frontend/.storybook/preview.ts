import type { Preview } from '@storybook/svelte';

// Viewports used by Stake: game iframe, Popout S and Popout L (front-end communication guidelines).
const preview: Preview = {
	parameters: {
		layout: 'fullscreen',
		viewport: {
			options: {
				stake: { name: 'Stake iframe', styles: { width: '1200px', height: '675px' } },
				popoutS: { name: 'Popout S', styles: { width: '400px', height: '225px' } },
				popoutL: { name: 'Popout L', styles: { width: '800px', height: '450px' } },
				phone: { name: 'Phone portrait', styles: { width: '390px', height: '844px' } },
				tablet: { name: 'Tablet', styles: { width: '1024px', height: '768px' } },
			},
		},
	},
	initialGlobals: { viewport: { value: 'stake', isRotated: false } },
};

export default preview;
