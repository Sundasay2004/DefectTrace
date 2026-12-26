# DefectTrace
**Can a camera pipeline erase a scratch before the inspection model sees it?**

DefectTrace measures the behavior of an unknown 4× grayscale resizer with two PNGs. It recommends a small set of shifted inputs for preserving dark horizontal and vertical scratches. Use it when comparing preprocessing paths, migrating an inspection model or testing a camera SDK with an accessible image input and output.

[Offline explorer](explorer.html) (download and open locally) · [Research note](DefectTrace.pdf) · [Results](results/summary.csv) · [Individual measurements](results/measurements.csv)

## Try a known resizer
Use Python 3.12 in a virtual environment. The audit requires NumPy and Pillow only. The pinned versions match the experiment.
```sh
python -m pip install -r requirements.txt
python defecttrace.py demo --method NEAREST
python -m unittest -v
```
With nearest sampling the first width has response [0, 0, 1, 0]. A one-pixel vertical mark survives at only one of four positions. The best two-view schedule is [0, 2] across all three widths. It takes four views to cover every position for the narrowest marks.

## Audit another pipeline
1. Run `python defecttrace.py generate` or use the included probes.
2. Send bars.png and flat.png through the same deterministic processing path. Save the resulting 64×64 grayscale PNGs under the same names in a new folder called outputs. Keep the original probes unchanged.
3. Run `python defecttrace.py audit --folder outputs --threshold 0.22 --budget 2 > audit.json`.
4. Read response[orientation][width index][phase]. Orientations are vertical then horizontal. Widths are 1, 2, 3 source pixels. Phase is the starting coordinate modulo four. A value of 0.25 means 25% of source darkening remains at the strongest measured location.
5. For each recommended d, translate the original content right and down by d source pixels before resizing, using real margins where available. Register detections back to the source and ignore padded edges. Validate on labeled parts before changing inspection settings.

**diagonal_shifts** maximizes covered chart cells at the given budget. **minimum_schedule** reaches the chart's threshold ceiling with the fewest views. **guarded_schedule** additionally covers a relaxed threshold. **peak_schedule** preserves all chart maxima. A minimum schedule can be short because a scratch is unreachable. Always inspect low responses. Exact matches concern only these probe outputs. Unknown operators can mimic known ones.

## Reproduce the evaluation
Install ImageMagick 7 with the magick command on PATH. Run `python benchmark.py` from this folder (overwrites the two CSVs). Tested on ImageMagick 7.1.1-43 Q16. For the paper run `python -m pip install reportlab` and `python report.py` using the supplied results. Interpret the narrative as a snapshot of this run.

At 22% retention, 17 adaptive views across nine equally weighted paths covered 4,006 cases. A 36-view sweep covered 4,023. The calibrated two-view policy tied the fixed two-pixel shift on eight paths. Its entire gain came from one constructed stress test. See the paper for limits.

Research prototype by Sundas Malik with AI assistance for implementation, experiments and writing. Independent validation is pending.

Regenerate the offline explorer with `python explorer.py`. The proposed LinkedIn caption is in LinkedIn.txt.

## Privacy when testing your own images

The audit runs locally. The included images are generated calibration patterns and the benchmark rows come from synthetic scenes. No camera credentials or online service are required.

Keep private source frames in `private/` and processed PNGs in `outputs/`. These folders, local environment files and common key files are excluded from ordinary Git staging. Keep customer images and identifying filenames out of issues, pull requests and public screenshots. Use the supplied probes to reproduce a problem.

Check `git diff --cached` before each commit. Ignore rules cannot protect files already tracked or explicitly added with force. The benchmark writes to tracked CSVs in `results/`. Keep private measurements elsewhere.
