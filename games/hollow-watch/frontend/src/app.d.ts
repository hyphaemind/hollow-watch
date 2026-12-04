declare global {
	/** true in `vite dev` builds only (vite.config.ts define). */
	const __STUDIO_DEV__: boolean;
	/** true in `studio demo` builds only (vite build --mode demo). */
	const __STUDIO_DEMO__: boolean;
}

export {};
