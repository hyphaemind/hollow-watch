import './watch.css';
import { symbolArt } from './ui-symbols.mjs';
import { relics } from './relics.mjs';

const voyage = ['small_win', 'no_win', 'two_scatter_tease', 'big_win', 'night_watch_0_elder', 'boss_tier_1', 'descent_loss', 'night_watch_1_elder', 'boss_failed', 'descent_win', 'night_watch_2_elder', 'night_watch_retrigger', 'boss_tier_2', 'night_watch_3_elder', 'bullet_hole_cap', 'boss_tier_3', 'max_win', 'disconnect_mid_round'];

export function watchDeck(books) {
	const queue = voyage.filter(key => Object.hasOwn(books, key));
	let next = 0, chosen, last;
	return {
		choose(key) { if (queue.includes(key)) chosen = key; },
		draw(replay) {
			if (replay && last) return last;
			last = chosen ?? queue[next++ % queue.length];
			chosen = undefined;
			return last;
		},
	};
}

const icon = d => `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"><path d="${d}"/></svg>`;
const dial = `<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="46" fill="none" stroke="#ffda91" stroke-width="4" stroke-dasharray="1 5.02"/><path fill="#fff4bf" d="M50 5l6 16H44z"/></svg>`;

export function mountWatch(stage, labels, books, portraits) {
	const $ = id => document.getElementById(id);
	const deck = watchDeck(books);
	const spin = $('spin'), menu = $('case'), replay = $('replay');
	stage.classList.add('watch');
	stage.dataset.look = 'painted-harbor';
	$('view').innerHTML = '<div class="tide"></div><div class="coil"></div><div class="coil starboard"></div><div class="swell"></div>';
	const glyphs = $('glyphs');
	glyphs.insertAdjacentHTML('beforebegin', '<div id="cabinet"><i></i><i></i><i></i><i></i><div id="hunter"></div></div>');
	$('cabinet').append(glyphs);
	$('logo').insertAdjacentHTML('afterbegin','<div class="crest" aria-hidden="true"></div>');
	$('hud').insertAdjacentHTML('beforeend',`<button id="fast" aria-label="Quick spin" aria-pressed="false">${icon('M4 5l8 7-8 7zM13 5l8 7-8 7z')}</button><button id="rules" aria-label="How to play">i</button>`);
	const title = (button, text) => { button.title = text; button.setAttribute('aria-label', text); };
	replay.innerHTML = icon('M4 5v6h6M4 11a8 8 0 1 1 1 6');
	title(replay, 'Replay last round');
	$('sound').innerHTML = icon('M3 9h4l5-4v14l-5-4H3zM16 9q3 3 0 6M19 5q7 7 0 14');
	$('sound').title = 'Sound on / off';
	$('fast').title = 'Quick spin';
	const selector = menu.parentElement;
	selector.firstElementChild.innerHTML = icon('M3 6h7l2 2h9v11H3zM7 12h10M7 15h6');
	selector.title = 'Choose a recorded round';
	menu.setAttribute('aria-label', 'Choose a recorded round');
	menu.addEventListener('change', () => {
		deck.choose(menu.value);
		$('status').textContent = `${menu.selectedOptions[0].text} · Press Spin`;
		selector.dataset.chosen = '';
	});
	const dialog = document.createElement('dialog');
	dialog.className = 'watch-help';
	dialog.setAttribute('aria-labelledby', 'guide-title');
	dialog.innerHTML = `<h2 id="guide-title">The night watch</h2><p>Spin to play the next of 18 recorded rounds in a fixed cycle. No bets or money. These examples do not represent win odds.</p><p>Read the five reels from left to right. Gold marks the paid symbols. Round win shows the recorded multiplier, not a balance.</p><p><b>Night Watch</b> brings free spins and sticky wilds. <b>Boss Hunt</b> turns two reels into a firing line. <b>The Descent</b> tracks the pot and spare bullets.</p><p>Use the folder to pick a round, the circular arrow to replay and the double arrow for quick spins. Space spins or skips the count.</p><a href="?view=street">Explore the 3D street</a><form method="dialog"><button>Back to the watch</button></form>`;
	stage.append(dialog);
	$('rules').onclick = () => dialog.showModal();
	$('fast').onclick = () => $('fast').setAttribute('aria-pressed', String(!quick()));
	const quick = () => $('fast').getAttribute('aria-pressed') === 'true';
	document.addEventListener('keydown', e => {
		if (e.code !== 'Space' || e.altKey || e.ctrlKey || e.metaKey || dialog.open || e.target.closest('select,button,a,input')) return;
		e.preventDefault();
		if (!e.repeat) spin.click();
	});
	spin.insertAdjacentHTML('beforebegin', `<div id="bezel">${dial}</div>`);
	$('bezel').append(spin);
	const blank = books.no_win[0].grid;
	const faceFor = code => portraits[code] ? `<img src="${portraits[code]}" draggable="false" alt="">` : relics[code] ?? symbolArt(code)?.svg ?? '';
	const columns = blank.map((symbols, col) => {
		const reel = document.createElement('div');
		reel.className = 'reel';
		reel.style.setProperty('--delay', `${col * 44}ms`);
		const strip = document.createElement('div');
		strip.className = 'strip';
		strip.setAttribute('aria-hidden','true');
		strip.innerHTML = [...symbols,...symbols].map(symbol => `<div>${faceFor(symbol)}</div>`).join('');
		reel.append(strip);
		for (const label of labels.slice(col*3,col*3+3)) reel.append(label.element);
		glyphs.append(reel);
		return reel;
	});
	let round = 0, previousPhase;
	return {
		quick, faceFor,
		next(repeat) {
			const key = deck.draw(repeat);
			if (!repeat) { round++; delete selector.dataset.chosen; menu.selectedIndex = -1; }
			stage.dataset.round = String(round);
			return books[key];
		},
		lock(value) { replay.disabled = value || !round; $('fast').disabled = value; $('rules').disabled = value; },
		pose(state) {
			const { grid, landed, phase, boss } = state;
			if (phase === previousPhase && phase !== 'land') return;
			previousPhase = phase;
			const rolling = ['advance','land','anticipate'].includes(phase);
			for (const [i, reel] of columns.entries()) {
				reel.classList.toggle('rolling', rolling && landed[i] == null);
				reel.classList.toggle('waiting', !grid?.[i] && !rolling);
			}
			if (boss) $('hunter').dataset.tier = boss.tier;
		},
	};
}