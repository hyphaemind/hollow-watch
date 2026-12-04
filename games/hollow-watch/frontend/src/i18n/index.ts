import { STANDARD_EN, STANDARD_ES, STANDARD_SOCIAL_EN } from 'studio-slot-game';
import { en } from './en';
import { sweeps_en } from './sweeps_en';

export const messages = { en: { ...STANDARD_EN, ...en }, es: { ...STANDARD_ES } };
/** Social mode (sweeps_en): English only, restricted terms replaced. */
export const social = { ...STANDARD_SOCIAL_EN, ...sweeps_en };
