---
name: oral-video-editing
description: Use when turning raw talking-head or oral narration footage plus a script into a polished short video with pause removal, whisper.cpp ASR timing, subtitles, synced headline text, AI-image B-roll, audio cleanup, and a contact-sheet preview.
---

# Oral Video Editing

## Overview

Create a finished oral/talking-head short video from a raw recording and script. The reliable pattern is: cut pauses first, run ASR on the cut audio, then drive subtitles and headline text from ASR timestamps instead of hand-estimated timing.

## Inputs

- Raw oral video, ideally `source_video.mp4`
- Final script text, split into subtitle-sized lines or sentences
- AI B-roll images matching key script moments, pure images with no embedded text
- Local `ffmpeg`; `whisper.cpp` for ASR timestamps
- Optional fonts for subtitles and headline text

## Outputs

- Edited final video, usually `final.mp4`
- Cut video/audio intermediates
- ASR SRT/JSON from the cut audio
- Corrected subtitle timing file
- Preview contact sheet
- Validation notes or JSON

## Workflow

1. **Cut pauses first**
   - Detect long silences or speech gaps in the raw oral video.
   - Export the cut video and cut audio.
   - Treat the cut audio as the only timing source from this point onward.

2. **Run whisper.cpp on cut audio**
   - Use `whisper.cpp` against the cut audio, not raw audio.
   - Export SRT and JSON if possible.
   - ASR text may be wrong; timestamps are the important artifact.

3. **Lay out subtitles and headline text from ASR**
   - Replace ASR text with the correct script text while keeping ASR time spans.
   - Bind headline/big text to the ASR segment where the keyword or hook is spoken.
   - Do not hand-estimate subtitle or headline timing.
   - Remove decorative punctuation from subtitles, but preserve meaning-changing marks such as decimal points in `2.5m`.

4. **Add AI-image B-roll**
   - Use pure image B-roll: no labels, no captions baked into the image.
   - Cover only important visual moments; keep oral footage as the base.
   - Add a slight push-in/Ken Burns effect to every B-roll image.
   - Avoid repeating a final image just to fill time.

5. **Clean audio**
   - Apply high-pass filtering, denoise, compression, and loudness normalization.
   - Check that speech is clear and not clipped.

6. **Export and preview**
   - Export the final video.
   - Generate a contact sheet with representative timestamps.
   - Validate size, duration, audio stream, subtitle placement, B-roll schedule, and ending.

## Recommended Defaults

| Item | Default |
| --- | --- |
| Canvas | 720×960, 30 fps |
| Subtitles | White text, black stroke, no box |
| Subtitle font | Use provided font; otherwise fallback to system CJK |
| Subtitle punctuation | Remove decorative punctuation, preserve decimals |
| Headline text | Bold, centered, black rounded box |
| B-roll | Pure AI images, slight push-in |
| Audio chain | `highpass + afftdn + compand + loudnorm` |

## Bundled Helpers

- `scripts/asr_timestamp_workflow.sh`: template for whisper.cpp ASR on cut audio.
- `scripts/v9_reference_make_auto_broll.py`: reference MoviePy/FFmpeg implementation to copy and adapt.
- `scripts/font_config.py`: font priority helper.
- `references/quality_gate.md`: final QA checklist.
- `examples/`: sample SRT, validation JSON, and contact sheet.

## Adaptation Steps

1. Copy `scripts/v9_reference_make_auto_broll.py` into the project.
2. Replace input paths, script lines, headline schedule, B-roll image paths, and output names.
3. Run the script to make the cut video/audio and final render.
4. Run `scripts/asr_timestamp_workflow.sh` or equivalent whisper.cpp command on the cut audio.
5. Replace subtitle timing with corrected script text while preserving ASR timestamps.
6. Re-render, generate contact sheet, and run the quality gate.

## Common Mistakes

- Running ASR on raw audio after cutting pauses.
- Hand-estimating subtitle timing instead of using ASR timestamps.
- Removing meaning-changing punctuation such as decimal points in measurements.
- Using B-roll images with text baked in.
- Adding too much B-roll and hiding the speaker.
- Skipping audio normalization before delivery.
