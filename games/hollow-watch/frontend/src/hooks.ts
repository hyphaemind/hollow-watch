import type { Reroute } from '@sveltejs/kit';

/** Stake may open the build as `<folder>/index.html`; route it like `<folder>/` (the single game page). */
export const reroute: Reroute = ({ url }) => (url.pathname.endsWith('/index.html') ? url.pathname.slice(0, -'index.html'.length) : undefined);
