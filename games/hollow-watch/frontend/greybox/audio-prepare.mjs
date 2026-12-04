// Usage: node audio-prepare.mjs <directory containing the original MP3s>
import { spawnSync } from 'node:child_process';
import { mkdirSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

if (!process.argv[2]) throw new Error('Supply the read-only audio-src directory.');
const output = fileURLToPath(new URL('./audio/', import.meta.url));
const input = resolve(process.argv[2]);
if (resolve(output).toLowerCase() === input.toLowerCase()) throw new Error('Input must not be the output directory.');
mkdirSync(output, { recursive: true });

// Name, start, length, tail fade, high/low-pass Hz, pre-encode peak target in dBFS.
const takes = [
	['brass_counter_tick', .073, .069, .020, 540, 7200, -4],
	['bullet_wood_impact', 0, .225, .087, 95, 5900, -4],
	['foghorn', 0, 2.30, .800, 85, 1450, -13],
	['harbor_rain_ambience_loop', 0, 20, 0, 140, 7700, -3.5],
	['painting_tear', 0, .74, .130, 125, 6200, -5],
	['revolver_cock', .295, .323, .045, 210, 6400, -4],
	['revolver_shot', 0, .57, .360, 95, 7600, -3],
	['ship_bell', 0, 1.98, .510, 180, 5800, -4],
	['shutter_slam', 0, .29, .110, 65, 4400, -3],
];

function ffmpeg(args) {
	const result = spawnSync('ffmpeg', ['-hide_banner', '-nostdin', ...args], { encoding: 'utf8' });
	if (result.error) throw result.error;
	if (result.status !== 0) throw new Error(result.stderr);
	return result.stderr;
}

let total = 0, inline = 0;
for (const [name, start, length, tail, high, low, peak] of takes) {
	const common = ['-i', join(input, `${name}.mp3`), '-vn'];
	const eq = `aformat=sample_rates=44100:channel_layouts=mono,highpass=f=${high},lowpass=f=${low}`;
	const loop = name === 'harbor_rain_ambience_loop';
	// Move the seam into a tail-to-head crossfade, then append it to the uninterrupted middle.
	const filters = loop ? `[0:a]${eq},asplit=3[h][m][t];[h]atrim=end=0.16,asetpts=PTS-STARTPTS[head];` +
		'[m]atrim=start=0.16:end=19.84,asetpts=PTS-STARTPTS[mid];[t]atrim=start=19.84:end=20,asetpts=PTS-STARTPTS[tail];' +
		'[tail][head]acrossfade=d=0.16:c1=tri:c2=tri[seam];[mid][seam]concat=n=2:v=0:a=1,' :
		`[0:a]${eq},atrim=start=${start}:duration=${length},asetpts=PTS-STARTPTS,` +
		`afade=t=in:d=${name === 'foghorn' ? .065 : .002},afade=t=out:st=${(length - tail).toFixed(3)}:d=${tail},`;
	const meter = ffmpeg([...common, '-filter_complex', `${filters}volumedetect`, '-f', 'null', '-']);
	const measured = Number(meter.match(/max_volume: ([-\d.]+) dB/)?.[1]);
	if (!Number.isFinite(measured)) throw new Error(`Could not meter ${name}`);
	const file = join(output, `${name}.mp3`);
	const encode = level => ffmpeg(['-y', ...common, '-filter_complex', `${filters}volume=${level.toFixed(2)}dB`,
		'-map_metadata', '-1', '-c:a', 'libmp3lame', '-b:a', loop ? '64k' : '80k', file]);
	const truePeak = () => Number(ffmpeg(['-i', file, '-af', 'ebur128=peak=true', '-f', 'null', '-'])
		.match(/\bPeak:\s+([-\d.]+) dBFS/)?.[1]);
	const level = peak - measured;
	encode(level);
	let encoded = truePeak();
	if (encoded > -2) {
		encode(level - encoded - 2.6);
		encoded = truePeak();
	}
	if (!Number.isFinite(encoded) || encoded > -2) throw new Error(`Unsafe encoded peak on ${name}: ${encoded} dBTP`);
	const bytes = statSync(file).size;
	total += bytes;
	inline += Math.ceil(bytes / 3) * 4;
	console.log(`${name}: ${bytes} bytes, ${encoded} dBTP`);
}
console.log(`MP3 total: ${total} bytes; base64 total: ${inline} bytes`);
if (inline > 450_000) throw new Error('Embedded audio budget exceeded.');
