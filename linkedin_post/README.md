# LinkedIn Post Package: Geometry of Roll-Call Voting (PCA)

This folder contains the complete, production-ready assets for the LinkedIn showcase post.

## Contents

- **`generate_spinning_video.py`**: The complete, standalone Python script used to render the 240 frames, compute PCA manifolds, format serif typography, center party keys, and encode the MP4 and animated GIF via FFmpeg.
- **`post_copy.txt`**: The exact copy-paste LinkedIn post text, carefully crafted with an eager, fast-paced technical voice, with zero emojis, zero contrastive framing, zero em-dashes, zero dramatic sentences, and zero rhetorical questions.
- **`spinning_legislatures.mp4`**: High-definition (1080p, 1920x1080, 24 fps) synchronized 3D rotating manifolds for the United States, France, and Brazil. Includes the chart title, subtitle, core takeaway banner, country silhouettes, system labels, and key accuracy metrics.
- **`spinning_legislatures.gif`**: Optimized looping animated GIF (1280x720, 15 fps) for platforms or messaging channels where video upload is not supported.
- **`preview_card.png`**: High-resolution 300 DPI static preview graphic of the three comparative manifolds.

## How to Re-generate the Animation

To re-run or customize the animation:

```bash
python3 linkedin_post/generate_spinning_video.py
```
*(Requires `matplotlib`, `numpy`, and `ffmpeg`)*

## How to Post on LinkedIn

1. Open LinkedIn and create a new post.
2. Paste the text from `post_copy.txt`.
3. Attach `spinning_legislatures.mp4` as the video attachment (LinkedIn automatically autoplays native MP4 videos in users' feeds).
4. Update the portfolio link at the end (`https://aniketjain.dev/voting-pca` or your GitHub Pages URL `https://<username>.github.io/voting_pca/`).

## Visual Composition Specifications

- **Canvas**: 1920 × 1080 px (16:9 widescreen)
- **Background Tone**: `#F6F3EC` (Warm Luxury Ivory / Cream)
- **Banner Container**: `#EDE8DE` (Soft Warm Tan) with `#D8CFBF` hairline border
- **Primary Typography**: `#241B16` (Deep Redwood Bark / Dark Walnut)
- **Accent Theme**: `#8B381A` (Rich Redwood Tree Bark / Burnt Sienna)
- **Rotation**: 360° continuous azimuthal rotation at 16° elevation (240 frames, 24 fps)
- **Emblem Silhouettes**: Placed cleanly above country headers without overlapping 3D data points
