# H3 Shot Lab

**A ComfyUI workflow for previewing, refining and comparing MiniMax H3 game-trailer shots.** A trailer artist can check a camera move or a material in a six-step preview. If the take works, a switch sends the same shot through a higher-resolution pass. The experiment tools let a second reviewer compare model settings without seeing their labels.

[ComfyUI workflow JSON](workflows/H3-Shot-Desk.json) · [Reference image](workflows/h3-material-study.png) · [节点设计与中文使用说明](workflows/README.zh.md)

## A shot through both passes

A light moves across a matte red sphere and a steel sphere in a locked shot. Follow the highlight on the steel sphere across the three columns. The top row shows the preview and the bottom row shows the refined take at the same frames.

![Frames 6, 59 and 111 of the material study, with preview above and refinement below](workflows/results/material-comparison.jpg)

| Stage | Output | Execution time on one RTX 5090 |
| --- | --- | --- |
| [Six-step preview](workflows/results/material-preview.mp4) | 608 × 352 | 111.67 s with no cached nodes |
| [Refine the selected take](workflows/results/material-refined.mp4) | 896 × 512 | 34.00 s **additional**, with the preview sampler cached |

Both MP4s decode to 124 frames at 24 fps and contain an AAC audio track. The timings come from one shot with seed 41 on ComfyUI 0.34.2. The second run records a cache hit on sampler node 25. The comparison establishes the cost of refining this take in the same session. [Execution record and clip hashes](workflows/results/material-run.json)

## How the ComfyUI workflow is built

The canvas groups 28 nodes into shot controls, model loading, conditioning and preview, refinement, and output. Its design centers on three decisions. [Annotated workflow map](workflows/shot-desk-map.png)

| Design decision | Implementation | What it lets the artist do |
| --- | --- | --- |
| Put shot controls in one place | The reference image, shot direction, fixed seed, material and motion LoRA weights, and refinement switch sit together. The weights feed the model loaders directly. | Adjust one variable for the next take and see exactly what changed. |
| Split sampling after step six | A ten-step beta schedule feeds two samplers. The first sampler's denoised output feeds both the preview path and the refinement branch. A lazy switch selects which path to evaluate. | Review the first six steps immediately. When that result is still cached, an approved take only needs upscaling and the remaining four sampling steps. |
| Share audio and export settings | The refinement branch splits the audio and video latents, upscales only the video, then rejoins them. Both paths feed the same video decoder, audio decoder and MP4 writer. | Switch resolution while keeping the frame rate, audio path and file format consistent. |

### Run the included shot

1. Configure the H3 models and the 3D latent upscaler listed in the [dependency table](workflows/README.zh.md#运行依赖). Put `h3-material-study.png` in ComfyUI's `input` folder.
2. Import `workflows/H3-Shot-Desk.json`. With **Refine approved shot?** off, queue the workflow and inspect the preview.
3. Leave the reference, prompt, seed and LoRA weights fixed. Turn refinement on and queue it again in the same session. The MP4s appear under `output/h3-shot-lab/`.

## Try it without a GPU

Python 3.9+ with the standard library is sufficient.

```shell
python demo.py runs/demo
```

Open `runs/demo/reviewer/index.html`. The four included animations are timing diagrams. Watch the moving marker and decide whether the red link breaks on contact. Mark material and identity N/A, then download your ratings. The demo report uses **simulated reviewers** to illustrate disagreement handling. The material study above contains the actual H3 renders.

## Run a rendering experiment

1. Start with `workflows/H3-Shot-Desk.json` and save a scene copy as `scene.json` after setting the reference and prompt. The adapter also supports the earlier multi-reference canvas using VideoHelperSuite. Node and model requirements for the included canvas are in the workflow guide.
2. Generate four configurations with one command.

   ```shell
   python shot_lab.py scene.json runs/scout-41 --shot scout --seed 41
   ```

   The arms are base, style, action and both. Style enables Mystic at 0.5 and action enables Wushu at 0.3. Turbo stays enabled. Each arm uses the same seed, references and shot prompt. The manifest fingerprints the source and each emitted canvas. Keep reference files, model versions and software versions fixed for a paired comparison.
3. Open each generated canvas in ComfyUI and render. In H3 Shot Desk the stage control selects the latent passed to the shared export. On the earlier canvas the adapter mutes the second output in preview mode. In the generated `inventory.csv`, enter the actual media path for each arm and a common shot brief. Record rendering failures, retries, elapsed seconds and cache state in `measurements.csv`. If one arm fails, preserve the attempt log and omit that clip from the review inventory. The report counts unresolved or missing comparisons in represented blocks.
4. Build one review pack. Inventories can combine multiple shots and seeds. Paths are relative to the final inventory file or absolute on the operator's computer.

   ```shell
   python review.py pack runs/scout-41/inventory.csv runs/review-01
   ```

   Give **only the reviewer folder** to two reviewers independently. Each opens its HTML locally, plays the anonymized clips, scores four criteria and exports a vote file. Use separate browser profiles or devices for independent reviews. The operator retains the separate `key.json`. Clip bytes are copied intact. Remove any burned-in parameter names and source metadata before a formal blinded study.
5. Compare the votes and estimate the priority for a new shot. The same commands work against the included demonstration.

   ```shell
   python review.py report runs/demo/key.json runs/demo/simulated-A.json runs/demo/simulated-B.json
   python triage.py --batch runs/demo/key.json runs/demo/simulated-report.json
   ```

   For real reviews, use your exported files and add `--output results.json` to the report command. Pass that file to `triage.py`. Add one `--batch KEY REPORT` per historical batch.
6. For an accepted configuration generate full canvases with the same source and seed, adding `--stage full` and choosing a fresh output directory. Queue the selected arm and verify the final render. Cache reuse and elapsed time depend on the local runtime.

## Read the results

| Output | Decision it supports |
| --- | --- |
| Agreement by criterion | Inspect raw agreement and Cohen’s kappa. The comparable count excludes N/A. A null kappa means there are no comparable pairs or chance agreement equals one. |
| Investigation queue | A disagreement on any check goes to human review. Unanimous failures go to rework. Each entry retains the reviewers’ evidence and the shot, seed and arm. |
| Paired contrasts | Count wins, losses and ties against base within the same shot, seed and stage. Disagreements and missing arms are separated from resolved pairs. |
| Historical review priority | For each arm and stage, estimate how often a distinct historical shot produced a disagreement or rejection. A conservative upper bound routes small or uncertain groups to standard review. |

The priority rule uses a 95% Wilson upper bound and counts a shot once even if it has multiple seeds. The provisional defaults are at least five distinct shots and an upper bound at most 0.35 for routine spot-checking. The held-out test omits all seeds of the target shot and reports how often an issue would have entered the routine queue. Both queues involve review. This is a configuration-level baseline. It has no video-content features and its thresholds have not been calibrated on production data.

## Implementation and verification

The project includes the ComfyUI canvas, experiment adapter, review interface, analysis and review-priority logic. Rendering requires separately installed model weights and compatible nodes. [MiniMax H3](https://github.com/MiniMax-AI/MiniMax-H3) · [ComfyUI](https://github.com/Comfy-Org/ComfyUI)

```shell
python -m unittest discover -s tests -v
```

[中文评测方案](ANALYSIS.zh.md)

