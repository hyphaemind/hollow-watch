# Foley credits and processing

Source: ElevenLabs sound effects generated 2026-12-03 for Hollow Watch. The prompt descriptions below summarize the takes rather than quote the original prompts. Only the processed MP3s are included; the raw takes remain outside the served source.

| Cue | Prompt summary | Processing before encoding |
| --- | --- | --- |
| `brass_counter_tick` | Small brass counter clicking mechanically | Isolated one click, 73–142 ms; 540 Hz high-pass; 7.2 kHz low-pass; 20 ms tail fade; −4 dBFS peak target. |
| `bullet_wood_impact` | Bullet striking and splintering wood | First 225 ms; 95 Hz high-pass; 5.9 kHz low-pass; 87 ms tail fade; −4 dBFS peak target. |
| `foghorn` | Long, loud harbor foghorn | First 2.30 s; 85 Hz high-pass; 1.45 kHz low-pass; 65 ms in/800 ms out; −13 dBFS peak target plus low playback gain. |
| `harbor_rain_ambience_loop` | Quiet, continuous rain in a harbor | 140 Hz high-pass; 7.7 kHz low-pass; 160 ms tail-to-head crossfade across the loop boundary (19.84 s PCM); −3.5 dBFS peak target. |
| `painting_tear` | Canvas ripping and a frame rattling | First 740 ms; 125 Hz high-pass; 6.2 kHz low-pass; 130 ms tail fade; −5 dBFS peak target. |
| `revolver_cock` | Revolver cylinder cycling and hammer cocking | Kept 295–618 ms for the short cylinder action; 210 Hz high-pass; 6.4 kHz low-pass; 45 ms tail fade; −4 dBFS peak target. |
| `revolver_shot` | Loud revolver crack with a short echo | Kept the onset and first 570 ms; 95 Hz high-pass; 7.6 kHz low-pass; 360 ms echo fade; −3 dBFS peak target. |
| `ship_bell` | Two strikes of a harbor ship bell | First 1.98 s; 180 Hz high-pass; 5.8 kHz low-pass; 510 ms tail fade; −4 dBFS peak target. |
| `shutter_slam` | A wooden shutter with a heavy closing thunk | First 290 ms; 65 Hz high-pass; 4.4 kHz low-pass; 110 ms tail fade; −3 dBFS peak target. |

The short cues have a 2 ms onset fade unless stated otherwise. All cues are mono at 44.1 kHz; the rain is encoded at 64 kbps and the one-shots at 80 kbps. Run `node audio-prepare.mjs <audio-src-directory>` from the greybox to reproduce the processing with FFmpeg. Table peak targets are pre-encode. The script pulls back any MP3 that decodes above −2 dBTP, then verifies the final encode. The playback mix and master limiter add further headroom.

The ElevenLabs Prohibited Use Policy restricts real-money gambling. This build is a no-money recorded demo, not clearance for commercial or real-money use. Before any real-money or commercial release, review the policy and replace or remove the ElevenLabs takes as required. Removing MP3s before rebuilding leaves the procedural fallback in place (including a synthetic rain bed).
