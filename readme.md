# Measuring lunar gravity from an astronaut’s jump

**John Young’s two Apollo 16 flag salutes give a mean downward acceleration of 1.78 m/s².** The individual estimates are 1.75 and 1.80 m/s². The mean is about 10% above NASA’s lunar surface reference of 1.62 m/s². Both estimates use measurements from the video and the physical height of Young’s life-support pack. [NASA lunar gravity reference](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/moon/)

[Watch John Young’s two flag salutes (MP4)](video/young-flag-salutes.mp4) · [Watch Neil Armstrong’s Apollo 11 jumps (MP4)](video/armstrong-jumps.mp4)

In the Apollo 11 clip, Neil Armstrong jumps behind Buzz Aldrin around mission time 109:44:28. Shadow and overlap obscure his body during the jumps. The calculation uses the clearer Apollo 16 recording, where Young’s backpack and both boots stay in view. Young is the astronaut on the **left** of the flag in the rover TV footage. Charlie Duke is taking the photographs on the right. [Apollo 11 mission journal](https://www.nasa.gov/wp-content/uploads/static/history/alsj/a11/a11.step.html#1094423) · [Apollo 16 video library and clip provenance](https://apollojournals.org/alsj/a16/video16.html#1202523)

## What the camera measured

![Two pairs of frames show the measured height of the lower backpack before each jump and the tracked midpoint of the entire backpack in flight.](diagrams/backpack-measurement.png)

The turquoise bracket on each standing frame spans the main portable life support system (PLSS), from its junction with the upper oxygen unit to its base. Its published height is 26 inches, or 0.6604 m. I read the two span measurements from the unscaled frames. The orange dot on each airborne frame marks the midpoint between the upper and lower outer edges of the entire rigid backpack assembly. Using a reference on Young puts the scale at his distance from the camera. [Hardware dimensions, page P-1](https://apollojournals.org/alsj/LM15_Portable_Life_Support_System_ppP1-5.pdf#page=1) · [Editable scale marks](data/calibration.csv)

| Jump | Scale frame and span | Fitted frames | Clip time | Measured acceleration | Gravity |
| --- | --- | --- | --- | ---: | ---: |
| First salute | 210 · 46 px | 238–270 | 8.00–9.07 s | 122.18 px/s² | 1.75 m/s² |
| Second salute | 309 · 45 px | 332–361 | 11.14–12.10 s | 122.97 px/s² | 1.80 m/s² |

Frame zero and time zero refer to the first displayed **video** frame of the source MPEG. The code reads each frame’s presentation timestamp. The fitted windows cover the interior of each jump, leaving out the push from the ground and the landing. The surrounding frames are saved so those choices can be inspected. [First takeoff sequence](frames/young-234.png) · [Second takeoff sequence](frames/young-329.png) · [All measurement frames](frames/)

## From pixels to gravity

![Measured backpack heights and fitted parabolas for both jumps, with time in seconds and height in metres relative to the fitted apex.](diagrams/jump-trajectories.png)

With image rows increasing downward, the airborne trajectory obeys $y(t)=a t^2+b t+c$. Its downward acceleration in pixels per second squared is $2a$. Multiplying by the image scale gives $g=2a\,(H/P)$, where $H$ is the pack’s physical height and $P$ is its apparent height in pixels. For the first salute this gives $122.18\,(0.6604/46)=1.75$ m/s². Averaging the two unrounded estimates gives 1.78 m/s².

For each frame the script locates the two backpack edges from the vertical brightness gradient in a narrow strip. It subtracts the row of the distant horizon to correct small vertical shifts of the TV image, then fits the corrected midpoint by least squares. The fit residuals are 0.59 and 0.56 pixels RMS. The calculation uses neither a published jump height nor the accepted gravity as an input. [Frame-by-frame measurements](data/track.csv) · [Full-precision results](data/results.json)

## Conclusions

The two jumps give nearly the same acceleration, differing by just **0.05 m/s²**. Their mean of **1.78 m/s²** is **0.16 m/s² above** the lunar surface reference. The reference of **1.62 m/s²** falls within the sensitivity range for each jump. [Full-precision results](data/results.json) · [NASA lunar gravity reference](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/moon/)

Varying the fit boundaries by two frames, the scale reading by three pixels, and the tracked point between the top, middle and bottom of the backpack gives **1.51–1.92 m/s²** for the first jump and **1.59–2.02 m/s²** for the second. These ranges describe how much the result changes across those choices. Both jumps share a camera angle and backpack scale, so averaging them can preserve a common measurement error. Pack tilt changes its apparent height, and moving an arm or leg can shift the backpack relative to the astronaut-plus-suit center of mass. [All 162 sensitivity fits](data/sensitivity.csv)

## Reproduce the result

The repository includes both videos, the original measurement MPEG, full-resolution PNGs of every fitted frame and its surrounding context, the two calibration images, and all generated data and diagrams. The analysis runs offline once its dependencies are installed. It was developed with Python 3.11 and FFmpeg/ffprobe 7.1.1.

From the repository root, with FFmpeg and ffprobe on your path, run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/analyze.py
```

This verifies the original MPEG’s SHA-256, decodes frames in presentation order, prints the numerical results, and regenerates `frames/`, `diagrams/`, `data/track.csv`, `data/sensitivity.csv`, and `data/results.json`. To try your own scale reading, edit `data/calibration.csv` with row coordinates from the original 352 × 240 PNGs and rerun the same command. The fit windows and tracking strips are defined in the analysis script. [Analysis code](scripts/analyze.py) · [Pinned Python packages](requirements.txt)

To restore the video files from their public archives, run

```sh
python3 scripts/fetch_videos.py
```

The download script checks the original Apollo 16 MPEG and each of four consecutive NASA+ Apollo 11 stream segments against saved SHA-256 values. It joins the Armstrong segments without re-encoding and makes an MP4 viewing copy of Young’s MPEG. All measurements use the original MPEG. [NASA+ Apollo 11 restoration](https://plus.nasa.gov/video/restored-apollo-11-moonwalk/) · [Ken Glover’s Apollo 16 measurement clip](https://apollojournals.org/alsj/a16/a16salute.mpg) · [Download code and checksums](scripts/fetch_videos.py)
