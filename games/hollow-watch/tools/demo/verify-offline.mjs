import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { readFileSync, writeFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const [target, mode = 'all'] = process.argv.slice(2);
const preview = mode === '--web' ? new URL(target) : null;
const location = preview ?? pathToFileURL(path.resolve(target, 'extracted/Hollow Watch.html'));
const root = fileURLToPath(new URL('../../', import.meta.url));
const { chromium } = await import(pathToFileURL(path.join(root, 'frontend/greybox/node_modules/playwright-core/index.mjs')));
const expected = JSON.parse(readFileSync(path.join(root, 'mock/outcomes.json'), 'utf8')).cases;
const executablePath = process.env.HW_BROWSER ||
    (process.platform === 'win32' ? 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' : undefined);
const viewports = [['desktop', 1280, 720], ['vertical', 360, 640]];
const captures = new Map([
    ['boss_tier_1', 'boss-grid'],
    ['night_watch_retrigger', 'retrigger'],
    ['descent_win', 'floor'],
]);

async function readRound(page) {
    return page.evaluate(() => ({
        phase: document.querySelector('#stage').dataset.phase,
        win: document.querySelector('#win').textContent,
        status: document.querySelector('#status').textContent,
        ready: !document.querySelector('#case').disabled,
    }));
}

async function settleCase(page, name, aspect, button) {
    if (!button) await page.selectOption('#case', name);
    await page.locator('#' + (button ?? 'spin')).press('Enter');

    let result;
    let shot = false;
    for (let tick = 0; tick < 230; tick++) {
        await page.clock.fastForward(2400);
        result = await readRound(page);
        if (result.phase === 'error') throw new Error(JSON.stringify(result));
        if (!preview && !shot && captures.has(name) && result.phase.includes(captures.get(name))) {
            await page.clock.fastForward(90);
            const session = await page.context().newCDPSession(page);
            const { data } = await session.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
            writeFileSync(path.join(target, [aspect, name].join('-') + '.png'), Buffer.from(data, 'base64'));
            await session.detach();
            shot = true;
        }
        if (result.phase === 'settled' && result.ready) break;
    }

    assert.ok(result.ready && result.phase === 'settled', JSON.stringify({ name, ...result }));
    assert.equal(result.win, (expected[name].payoutMultiplier / 100).toFixed(2) + 'x', name);
    return { name, ...result };
}

const browser = await chromium.launch({
    executablePath,
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
    headless: true,
});

try {
    for (const [aspect, width, height] of viewports) {
        const context = await browser.newContext({
            viewport: { width, height }, offline: !preview, deviceScaleFactor: 1, reducedMotion: 'reduce',
        });
        try {
            const page = await context.newPage();
            const errors = [];
            const unexpected = [];
            const runs = [];
            page.on('pageerror', err => errors.push(String(err)));
            page.on('console', message => {
                if (message.type() === 'error') errors.push(message.text());
            });
            page.on('response', response => {
                if (response.status() >= 400) errors.push(response.status() + ' ' + response.url());
            });
            page.on('request', request => {
                const url = new URL(request.url());
                if (url.protocol !== 'http:' && url.protocol !== 'https:') return;
                if (!preview || url.origin !== preview.origin || !url.pathname.startsWith(preview.pathname)) {
                    unexpected.push(url.href);
                }
            });

            await page.clock.install({ time: new Date('2026-01-01T12:00:00Z') });
            await page.clock.pauseAt(new Date('2026-01-01T12:00:01Z'));
            await page.goto(location.href);
            await page.waitForSelector('#spin:enabled', { timeout: 15000 });
            if (preview) {
                assert.equal(await page.locator('#stage').getAttribute('data-look'), 'painted-harbor');
                await page.clock.fastForward(50);
                assert.equal(await page.locator('.reel .cell-seal:visible').count(), 15);
                assert.equal(await page.locator('.reel').count(), 5);
                await page.evaluate(() => Promise.all(Array.from(document.images, image => image.decode())));
                for (const id of ['spin', 'case', 'fast', 'replay', 'rules', 'sound']) {
                    const box = await page.locator('#' + id).boundingBox();
                    assert.ok(box && box.width >= 44 && box.height >= 44, `${aspect}: ${id} target`);
                }
                for (const [button, key] of [['spin', 'small_win'], ['replay', 'small_win'], ['spin', 'no_win']]) {
                    await settleCase(page, key, aspect, button);
                }
            }
            const menu = await page.locator('#case option').evaluateAll(
                options => options.map(option => option.value).filter(value => value !== 'rotation'),
            );
            if (preview || mode === 'all') assert.deepEqual([...menu].sort(), Object.keys(expected).sort());
            for (const name of menu) runs.push(await settleCase(page, name, aspect));

            assert.deepEqual(unexpected, []);
            assert.deepEqual(errors, []);
            console.log(aspect, runs.length + '/' + menu.length + ' recorded outcomes settled', 'unexpected requests: 0; browser errors: 0');
            if (!preview) {
                const report = { aspect, runs, network: unexpected, errs: errors };
                writeFileSync(path.join(target, 'offline-' + aspect + '.json'), JSON.stringify(report, null, 2));
            }
        } finally {
            await context.close();
        }
    }
} finally {
    await browser.close();
}
