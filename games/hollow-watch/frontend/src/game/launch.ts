import { HttpRgsTransport, parseLaunchParams, selectTransport, type LaunchParams, type RgsTransport } from 'studio-slot-core';
import { GAME } from '../generated/game';

/**
 * Production: always the real RGS from `rgs_url` (https only).
 * Development builds (`vite dev`): additionally allow http://localhost for the mock RGS
 * (`studio rgs-mock <id>`). There is no fixture fallback here: without launch parameters the game shows
 * a connection error, exactly like a misconfigured production launch. Fixtures live only in Storybook/tests.
 */
export function createLaunch(search: string): { launch: LaunchParams; transport: RgsTransport | null } {
	const launch = parseLaunchParams(search, { supportedLanguages: GAME.languages, allowInsecureLoopback: __STUDIO_DEV__ });
	const transport = selectTransport(launch, { http: (base, session) => new HttpRgsTransport(base, session) });
	return { launch, transport };
}
