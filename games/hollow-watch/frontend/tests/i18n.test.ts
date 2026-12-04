import { describe, expect, it } from 'vitest';
import { auditSocialCatalog, createI18n } from 'studio-slot-core';
import { messages, social } from '../src/i18n';

describe('i18n', () => {
	it('social catalog has no restricted wording', () => {
		expect(auditSocialCatalog({ messages, social })).toEqual([]);
		expect(() => createI18n({ messages, social }, 'en', true)).not.toThrow();
	});
	it('every language falls back to English keys', () => {
		const en = Object.keys(messages.en);
		for (const lang of Object.keys(messages)) {
			const i18n = createI18n({ messages, social }, lang, false);
			for (const key of en) expect(i18n.t(key)).not.toBe(key);
		}
	});
});
