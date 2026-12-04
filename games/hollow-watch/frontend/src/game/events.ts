import type { StandardBookEvent } from 'studio-slot-core';

/** Union of every event this title's math can emit. Extend with custom event interfaces. */
export type GameBookEvent = StandardBookEvent;

/** Schema guards for custom events: return an error message, or null when the event is valid. */
export const guards: Record<string, (e: Record<string, unknown>) => string | null> = {};
