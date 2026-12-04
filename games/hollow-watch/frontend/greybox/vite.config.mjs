import { fileURLToPath } from 'node:url';
import { createReadStream, existsSync, readFileSync } from 'node:fs';
import { basename, join } from 'node:path';
import { defineConfig } from 'vite';
import { cases } from './timeline.mjs';

const local = p => fileURLToPath(new URL(p, import.meta.url));
const types = { '.glb': 'model/gltf-binary', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.json': 'application/json' };
// Local art review only: the CC0 packs and Blender exports stay outside the repository.
const served = [['/harbor-local', 'HOLLOW_WATCH_HARBOR_DIR'], ['/cc0', 'HOLLOW_WATCH_CC0_DIR']];
export default defineConfig(({ mode }) => ({
	base: './',
	build: { license: mode === 'preview-public' ? { fileName: 'BUNDLED-LICENSES.md' } : false },
	server: { fs: { allow: [local('./'), local('../../layout/')] } },
	plugins: [{
		name: 'hollow-watch-recorded-preview',
		generateBundle() {
			if (mode !== 'preview-public') return;
			this.emitFile({ type: 'asset', fileName: 'CINZEL-OFL.txt', source: readFileSync(local('./art/Cinzel-OFL.txt')) });
		},
		resolveId(id) { if (id === 'virtual:recorded-preview') return '\0' + id; },
		load(id) {
			if (id !== '\0virtual:recorded-preview') return;
			if (mode !== 'preview-public') return 'export default {};';
			const source = JSON.parse(readFileSync(local('../../mock/outcomes.json'), 'utf8'));
			const books = Object.fromEntries(Object.keys(cases).map(key => [key, source.cases[key].events]));
			return `export default ${JSON.stringify(books)};`;
		},
	}, {
		name: 'hollow-watch-local-art',
		apply: 'serve',
		configureServer(server) {
			for (const [route, variable] of served) {
				const dir = process.env[variable];
				if (!dir) continue;
				server.middlewares.use(route, (req, res, next) => {
					const file = join(dir, basename(req.url.split('?')[0]));
					const type = types[file.slice(file.lastIndexOf('.'))];
					if (!type || !existsSync(file)) return next();
					res.setHeader('Content-Type', type);
					createReadStream(file).pipe(res);
				});
			}
		},
	}],
}));
