# Shorts Studio Offline

**Create vertical English and Tamil Shorts from an idea or script, with the video generated on your computer.** The installed app runs its story writer, picture generator, voices, animation, captions and export locally. Video creation uses no paid inference credits, API keys or watermark.

## Chennai comedy

![Stylized two-character Chennai auto-rickshaw video preview](examples/chennai-auto-preview.jpg)

The supplied reference is a fast Chennai street comedy with two characters, reaction shots, a yellow bag, rain and a final joke. This mode uses that broad style to create original scenes and dialogue. It does not copy the supplied video.

| English sample | Tamil sample |
|---|---|
| [Watch English](examples/chennai-auto-english.mp4) | [Watch Tamil](examples/chennai-auto-tamil.mp4) |

The videos feature two consistent stylized 3D dogs. Locally rendered rain, props, street, auto-rickshaw, voices, captions, framing and reactions support the dialogue. Choose a wide shot, close-up, mirror view or reaction by writing the matching action into a line.

## Other modes

The app keeps its other creation modes. The **Create today's 2 videos** button makes two new stories and exports each in English and Tamil. It saves them under `Videos/Shorts Studio/YYYY-MM-DD/Run HH-MM-SS/Video 01` and `Video 02`, with separate `English` and `Tamil` folders. Open the dated run folder to review and upload the MP4s.

- **Story idea** writes an English story and generates pictures for each scene.
- **My script** illustrates the English lines you supply.
- **Manual** animates a selected 3D character or photos you add.
- **Moving 3D** animates one consistent stylized character across scenes.
- **Chennai comedy** writes a two-character skit from an English or Tamil idea, or uses dialogue you enter. Export English, Tamil or both.

## Requirements

Windows 10 or 11 x64. The original computer uses an Intel Core i7 and Intel Iris Xe. A CPU with AVX2, OpenGL 3.3, 16 GB RAM and plenty of disk space are recommended. Generation works with the graphics device or software OpenGL. Close other memory-heavy apps on machines with 16 GB RAM.

Downloading models requires an internet connection. Once the model weights are installed, generation runs locally without internet access.

## Models and installation

Model weights are separate from source because they take several gigabytes. The installed launcher, Python environment, packages and local model assets live in the user's Windows application data. The following models are used.

| Folder | Model |
|---|---|
| story/ | OpenVINO Qwen2.5 1.5B Instruct int4 |
| models/sdxs/ | OpenVINO SDXS 512 |
| en-indic/ | IndicTrans2 English-to-Indic int8 ONNX |
| indic-en/ | IndicTrans2 Indic-to-English int8 ONNX |
| tamil/ | Piper HemaLatha and ValluvarNeural |
| Application folder | Kokoro int8 voice model and FFmpeg |

Review the creators' model licenses for your intended use. The source repository does not include multi-gigabyte model weights. The initial app was set up on the original laptop. A one-click installer for a fresh Windows PC remains future work.

## Use it

Open **Shorts Studio Offline** on the Windows desktop. Click **Create today's 2 videos** to make the daily English and Tamil story set. When it finishes, the dated output folder opens automatically. Review the MP4s and upload them to YouTube or Instagram yourself. To create a custom video instead, use the existing controls. For a new Chennai skit, select **Story idea**. For your own dialogue, select **My script** and prefix each line with A: or B:. Choose **English**, **Tamil** or **Both**, pick the second character and select **Chennai comedy**. Click **Generate video**.

The videos save under Videos/Shorts Studio. English and Tamil exports use separate folders. Each export has the MP4, voice track, subtitles and dialogue text.

## Source files

- src/studio.py contains the desktop interface, existing creation modes and one-click daily batch.
- src/skit.py prepares bilingual dialogue and renders the comedy mode.\n- src/duo_stage.py provides the reusable two-character motion rig.
- src/motion.py renders the single-character 3D mode.
- src/local_lang.py contains local translation and Tamil text shaping.
- src/engine.py calls the local story and dialogue writer.
- examples/ contains original sample exports made for this project.

## Known limits

Chennai comedy uses stylized characters, preset street locations, dialogue-driven movements and a limited prop set. Its models cannot match the photorealistic look of the reference. Tamil generation and translation may need corrections. Review names, culture, language, captions and lip sync before posting. For jokes that depend on exact wording, enter the Tamil dialogue yourself.

The original creation modes and optional AI background generation remain in the app. The daily batch uses two original premises selected from a built-in pool; story writing, images, translation, narration, captions and video export run locally. After both language exports finish, it removes temporary audio, generated scene images and render logs; each folder keeps the MP4, cover image, captions and story/script files. Videos generated by AI use local models, so rendering can take a few minutes.

The reference clip was supplied by the user and is not included in this repository. The sample videos above are original generated outputs.

