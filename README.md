# Oral Video Editing Skill

A Codex skill for turning a raw talking-head/oral video plus a script into a polished short video.

It guides agents through a reusable production pipeline:

1. Cut speaking pauses and export cut video/audio.
2. Run `whisper.cpp` ASR on the cut audio.
3. Use ASR timestamps to lay out subtitles and synced big headline text.
4. Add pure AI-image B-roll with a light push-in motion.
5. Clean audio with denoise, compression, and loudness normalization.
6. Export the final video and a preview contact sheet.

## Inputs

- Raw oral video, e.g. `source_video.mp4`
- Video script / final spoken copy
- Optional AI B-roll images
- Optional font files

## Output

- Edited oral video, e.g. `final.mp4`
- Contact sheet preview
- ASR/subtitle timing artifacts
- Validation notes

## Install

Install with Codex's GitHub skill installer:

```bash
python ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo Norascat/oral-video-editing-skill \
  --path skills/oral-video-editing
```

Restart Codex after installing so the skill is discovered.

## Use

Ask Codex something like:

```text
Use the oral-video-editing skill to edit this raw oral video using this script. Cut pauses, run whisper.cpp on the cut audio, time subtitles and big text from ASR, add AI-image B-roll, clean audio, and export a final video plus contact sheet.
```

The skill expects agents to adapt the bundled reference script to the current project rather than treating it as a fixed one-click app.

## Requirements

- Python 3
- `ffmpeg`
- `whisper.cpp`
- Python packages used by the reference script: `moviepy`, `Pillow`, `numpy`, `imageio-ffmpeg`

## Notes

- ASR must run on the cut audio, not the raw audio.
- Subtitle punctuation cleanup should preserve meaning-changing marks such as decimal points in measurements.
- B-roll images should be pure visuals without baked-in captions.
