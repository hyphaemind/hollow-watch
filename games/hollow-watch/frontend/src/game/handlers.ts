/**
 * Game-specific book-event handlers. Add one entry per custom event declared in game.yaml (events.custom)
 * and give it a type in events.ts, a fixture (`studio fixtures`) and a Storybook story.
 */
import type { PresenterContext } from 'studio-slot-game';
import type { GameBookEvent } from './events';

export const handlers: Partial<Record<string, (event: GameBookEvent, ctx: PresenterContext) => Promise<void> | void>> = {};
