"""
Script to generate the high-resolution 3D spinning animation video, animated GIF, 
and preview card for the LinkedIn post showcase.

Design specifications:
- Serif typography (Georgia) for Title, Subtitle, Takeaway, Country Names (Title Case), Parliaments, and System Types.
- Super-title removed.
- Large, prominent country silhouettes placed cleanly above country headers.
- Large, prominent country names, parliament subtitles, and metric chips.
- Mathematically centered party keys with explicit color names matching the 3D scatter points.
- Warm luxury ivory/cream, tan, and redwood bark editorial palette.
- Synchronized 360-degree rotation across 240 frames at 24 fps (10s seamless loop).
"""

import os
import sys
import json
import subprocess
import time
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, FancyBboxPatch, Circle
from mpl_toolkits.mplot3d import Axes3D
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(BASE_DIR, "src")
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_DIR = os.path.join(BASE_DIR, "linkedin_post")
os.makedirs(OUT_DIR, exist_ok=True)

sys.path.insert(0, SRC_DIR)
from run_pipeline import get_country_configs
from framework import CountryAnalysis


def main():
    print("[1/4] Loading country data and boundary silhouettes...")
    with open(os.path.join(DATA_DIR, 'country_silhouettes.json')) as f:
        geo = json.load(f)

    configs = {c['country_id']: c for c in get_country_configs()}
    countries = [
        {
            'id': 'us_multiyear',
            'name': 'United States',
            'parliament': 'House of Representatives (116th Congress)',
            'system': 'Two-Party Presidential System',
            'stat': 'PC1: 55.7%  •  1D Accuracy: 96.6%  •  Dimensions: k = 1',
            'legend_rows': [
                [('Democrat (Navy Blue)', '#1B4965'), ('Republican (Crimson Red)', '#A8201A')]
            ],
            'geo_key': 'United States of America',
            'geo_filter': lambda xs, ys: min(xs) > -130 and max(xs) < -65 and min(ys) > 23 and max(ys) < 50,
            'geo_bounds': (-126, -66, 23, 50),
            'sil_box': (0.135, 0.075),
            'party_colors': {
                'Democrat': '#1B4965',
                'Republican': '#A8201A',
                'Independent': '#2D6A4F',
                'Other': '#7A6A5E'
            }
        },
        {
            'id': 'france',
            'name': 'France',
            'parliament': 'Assemblée Nationale (15th Legislature)',
            'system': 'Semi-Presidential Multi-Party System',
            'stat': 'PC1: 32.3%  •  1D Accuracy: 67.2%  •  Dimensions: k > 10',
            'legend_rows': [
                [('Renaissance (Gold)', '#B87304'), ('Les Républicains (Navy)', '#235378')],
                [('MoDem (Orange)', '#BD5319'), ('Socialistes (Rose)', '#B23348'), ('LFI (Dark Red)', '#8E1717')]
            ],
            'geo_key': 'France',
            'geo_filter': lambda xs, ys: min(xs) > -6 and max(xs) < 11 and min(ys) > 41 and max(ys) < 52,
            'geo_bounds': (-5.5, 10.5, 41.2, 51.5),
            'sil_box': (0.105, 0.084),
            'party_colors': {
                'LREM / Renaissance': '#B87304',
                'Les Républicains (LR)': '#235378',
                'MoDem': '#BD5319',
                'Socialistes (SOC)': '#B23348',
                'La France Insoumise (LFI)': '#8E1717',
                'Gauche Démocrate et Républicaine (GDR)': '#6E1212',
                'UDI et Indépendants': '#217A79',
                'Agir Ensemble': '#2C6E91',
                'Libertés et Territoires (LT)': '#6E427E',
                'Non Inscrits (NI)': '#7A6A5E'
            }
        },
        {
            'id': 'brazil',
            'name': 'Brazil',
            'parliament': 'Câmara dos Deputados (57th Legislature)',
            'system': 'Coalition Presidentialism (21 Blocs)',
            'stat': 'PC1: 48.4%  •  1D Accuracy: 36.6%  •  Dimensions: k > 10',
            'legend_rows': [
                [('PL (Navy Blue)', '#1D3557'), ('PT (Dark Red)', '#8E1717'), ('União (Green)', '#2A6F62')],
                [('PP (Copper)', '#9E5822'), ('PSD (Cobalt Blue)', '#245C7D'), ('MDB (Olive)', '#3F6E4E')]
            ],
            'geo_key': 'Brazil',
            'geo_filter': lambda xs, ys: min(xs) > -75 and max(xs) < -34 and min(ys) > -35 and max(ys) < 6,
            'geo_bounds': (-74, -34, -34, 5.5),
            'sil_box': (0.098, 0.088),
            'party_colors': {
                'PL': '#1D3557',
                'PT': '#8E1717',
                'UNIÃO': '#2A6F62',
                'PP': '#9E5822',
                'REPUBLICANOS': '#5B3766',
                'PSD': '#245C7D',
                'MDB': '#3F6E4E',
                'PDT': '#AD4128',
                'PSB': '#BD6B22',
                'PSDB': '#225B87',
                'PSOL': '#781515',
                'PODE': '#287070',
                'PCdoB': '#991B1B',
                'AVANTE': '#2C5E7A',
                'PV': '#386B42',
                'SOLIDARIEDADE': '#94532B',
                'PATRIOTA': '#254E70',
                'CIDADANIA': '#A84C27',
                'NOVO': '#BD6B1A',
                'PSC': '#3E6649',
                'REDE': '#2A6A5B'
            }
        }
    ]

    for c in countries:
        cfg = configs[c['id']]
        ca = CountryAnalysis(
            country_id=cfg['country_id'],
            country_name=cfg['country_name'],
            parliament_name=cfg['parliament_name'],
            system_type=cfg['system_type'],
            raw_data_file=cfg['raw_data_file'],
            party_colors=cfg['party_colors'],
            min_votes_per_mp=cfg['min_votes_per_mp'],
            party_mapping=cfg.get('party_mapping', {})
        )
        ca.load_data().clean_and_pivot().fit_pca(max_components=10)
        c['df'] = ca.member_meta
        c['evr'] = ca.evr

    print("[2/4] Setting up canvas and warm sophisticated serif elements...")
    WIDTH, HEIGHT = 1920, 1080
    DPI = 100

    BG_COLOR = '#F6F3EC'
    TEXT_MAIN = '#241B16'
    TEXT_SUB = '#5A463B'
    TEXT_MUTED = '#7A675B'
    ACCENT_BROWN = '#8B381A'
    CARD_BG = '#EDE8DE'
    BORDER_COLOR = '#D8CFBF'
    SILHOUETTE_FILL = '#DCD3C3'
    SILHOUETTE_EDGE = '#9E8C78'

    SERIF_FONT = 'Georgia'

    fig = plt.figure(figsize=(WIDTH / DPI, HEIGHT / DPI), dpi=DPI, facecolor=BG_COLOR)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()

    # Main Title (Georgia, big, prominent)
    fig.text(0.5, 0.954, 'The Geometry of Roll-Call Voting in Three National Parliaments', 
             color=TEXT_MAIN, fontsize=28, fontweight='bold', ha='center', va='top', family=SERIF_FONT)

    # Subtitle (Georgia, italic)
    fig.text(0.5, 0.918, 'Decomposing bipartisan polarization against multi-party coalition spatial dispersion in 3D principal component space', 
             color=TEXT_SUB, fontsize=14.5, fontstyle='italic', ha='center', va='top', family=SERIF_FONT)

    # Takeaway banner (Georgia, clean, prominent)
    ax_banner = fig.add_axes([0.035, 0.844, 0.93, 0.052], facecolor=CARD_BG)
    ax_banner.set_xticks([])
    ax_banner.set_yticks([])
    for spine in ax_banner.spines.values():
        spine.set_color(BORDER_COLOR)
        spine.set_linewidth(1.0)

    ax_banner.add_patch(FancyBboxPatch((0.002, 0.1), 0.004, 0.8, boxstyle='round,pad=0.002', facecolor=ACCENT_BROWN, edgecolor='none'))

    ax_banner.text(0.015, 0.5, 'Core Takeaway:', color=ACCENT_BROWN, fontsize=13.5, fontweight='bold', va='center', ha='left', family=SERIF_FONT)
    ax_banner.text(0.125, 0.5, 'Two-party competition collapses into a single axis (US: 96.6% accuracy), whereas multi-party coalition politics require high-dimensional space (France: 67.2%, Brazil: 36.6%).', 
                   color=TEXT_MAIN, fontsize=12.2, va='center', ha='left', family=SERIF_FONT)

    col_xs = [0.035, 0.355, 0.675]
    col_w = 0.29
    ax_3d_list = []

    for i, c in enumerate(countries):
        cx = col_xs[i]
        center_x = cx + col_w / 2.0
        
        # 1. Silhouette
        sil_w, sil_h = c['sil_box']
        ax_sil = fig.add_axes([center_x - sil_w/2, 0.750, sil_w, sil_h], facecolor='none')
        ax_sil.axis('off')
        minx, maxx, miny, maxy = c['geo_bounds']
        for poly in geo[c['geo_key']]['geometry']['coordinates']:
            ring = poly[0]
            xs = [pt[0] for pt in ring]
            ys = [pt[1] for pt in ring]
            if c['geo_filter'](xs, ys):
                ax_sil.add_patch(Polygon(ring, facecolor=SILHOUETTE_FILL, edgecolor=SILHOUETTE_EDGE, linewidth=1.2, alpha=0.95))
        ax_sil.set_xlim(minx, maxx)
        ax_sil.set_ylim(miny, maxy)
        ax_sil.set_aspect('equal')
        
        # 2. Typography Header (Georgia, NOT all-caps)
        fig.text(center_x, 0.740, c['name'], color=TEXT_MAIN, fontsize=25, fontweight='bold', ha='center', va='top', family=SERIF_FONT)
        fig.text(center_x, 0.704, c['parliament'], color=TEXT_MUTED, fontsize=12, ha='center', va='top', family=SERIF_FONT)
        fig.text(center_x, 0.676, c['system'], color=TEXT_SUB, fontsize=13, fontweight='bold', ha='center', va='top', family=SERIF_FONT)
        
        # Metric chip
        ax_chip = fig.add_axes([cx + 0.012, 0.628, col_w - 0.024, 0.036], facecolor=CARD_BG)
        ax_chip.set_xticks([])
        ax_chip.set_yticks([])
        for spine in ax_chip.spines.values():
            spine.set_color(BORDER_COLOR)
            spine.set_linewidth(1.0)
        ax_chip.text(0.5, 0.5, c['stat'], color=ACCENT_BROWN, fontsize=11, fontweight='bold', ha='center', va='center', family=SERIF_FONT)

        # 3. 3D Plot
        ax_3d = fig.add_axes([cx - 0.02, 0.118, col_w + 0.04, 0.505], projection='3d', facecolor='none')
        ax_3d.patch.set_alpha(0.0)
        
        ax_3d.xaxis.set_pane_color((0.92, 0.89, 0.84, 0.25))
        ax_3d.yaxis.set_pane_color((0.92, 0.89, 0.84, 0.25))
        ax_3d.zaxis.set_pane_color((0.92, 0.89, 0.84, 0.25))
        
        ax_3d.xaxis._axinfo['grid']['color'] = (0.78, 0.73, 0.67, 0.55)
        ax_3d.yaxis._axinfo['grid']['color'] = (0.78, 0.73, 0.67, 0.55)
        ax_3d.zaxis._axinfo['grid']['color'] = (0.78, 0.73, 0.67, 0.55)
        
        ax_3d.tick_params(colors=TEXT_MUTED, labelsize=7.5, pad=-2)
        
        evr = c['evr']
        ax_3d.set_xlabel(f'PC1 ({evr[0]*100:.1f}%)', color=TEXT_SUB, fontsize=9.5, labelpad=-5)
        ax_3d.set_ylabel(f'PC2 ({evr[1]*100:.1f}%)', color=TEXT_SUB, fontsize=9.5, labelpad=-5)
        ax_3d.set_zlabel(f'PC3 ({evr[2]*100:.1f}%)', color=TEXT_SUB, fontsize=9.5, labelpad=-5)

        df = c['df']
        colors = c['party_colors']
        for party, grp in df.groupby('party'):
            col = colors.get(party, '#8C7769')
            ax_3d.scatter(grp['PC1'], grp['PC2'], grp['PC3'], c=col, s=40, alpha=0.92, edgecolors='#FFFFFF', linewidth=0.4)

        ax_3d_list.append(ax_3d)
        
        # 4. Mathematically Centered Legend Rows
        y_positions = [0.065, 0.025] if len(c['legend_rows']) == 2 else [0.045]
        dot_d_px = 12.0
        dot_gap_px = 7.0
        item_gap_px = 18.0
        
        for r_idx, row_items in enumerate(c['legend_rows']):
            y_pos = y_positions[r_idx]
            
            item_widths = []
            for label, col in row_items:
                t = fig.text(0, 0, label, fontsize=10.2, fontweight='600', family='sans-serif')
                tw = t.get_window_extent(renderer).width
                t.remove()
                item_w_px = dot_d_px + dot_gap_px + tw
                item_widths.append((item_w_px, tw, label, col))
                
            total_row_w_px = sum(w[0] for w in item_widths) + (len(row_items) - 1) * item_gap_px
            total_row_w_fig = total_row_w_px / 1920.0
            start_x = center_x - total_row_w_fig / 2.0
            
            cur_x_px = start_x * 1920.0
            for item_w_px, tw, label, col in item_widths:
                dot_center_x = (cur_x_px + dot_d_px / 2.0) / 1920.0
                text_x = (cur_x_px + dot_d_px + dot_gap_px) / 1920.0
                
                fig.patches.append(Circle((dot_center_x, y_pos), radius=0.0032, facecolor=col, edgecolor='#FFFFFF', linewidth=0.6, transform=fig.transFigure, figure=fig))
                fig.text(text_x, y_pos, label, color=TEXT_MAIN, fontsize=10.2, fontweight='600', family='sans-serif', va='center', ha='left')
                
                cur_x_px += item_w_px + item_gap_px

    # Save static preview card
    preview_path = os.path.join(OUT_DIR, "preview_card.png")
    fig.canvas.draw()
    plt.savefig(preview_path, dpi=DPI, facecolor=BG_COLOR)
    print(f"Saved static preview card: {preview_path}")

    # Set up video rendering
    num_frames = 240
    fps = 24
    mp4_path = os.path.join(OUT_DIR, "spinning_legislatures.mp4")
    gif_path = os.path.join(OUT_DIR, "spinning_legislatures.gif")

    print(f"[3/4] Rendering {num_frames} frames to MP4 video ({mp4_path})...")
    ffmpeg_cmd = [
        'ffmpeg', '-y',
        '-f', 'rawvideo',
        '-vcodec', 'rawvideo',
        '-s', f'{WIDTH}x{HEIGHT}',
        '-pix_fmt', 'rgba',
        '-r', str(fps),
        '-i', '-',
        '-an',
        '-vcodec', 'libx264',
        '-pix_fmt', 'yuv420p',
        '-crf', '18',
        '-preset', 'fast',
        mp4_path
    ]

    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    t0 = time.time()
    for frame_idx in range(num_frames):
        azim = (45.0 + frame_idx * (360.0 / num_frames)) % 360.0
        for ax_3d in ax_3d_list:
            ax_3d.view_init(elev=16, azim=azim)
        
        fig.canvas.draw()
        raw_rgba = fig.canvas.buffer_rgba().tobytes()
        proc.stdin.write(raw_rgba)

        if (frame_idx + 1) % 40 == 0 or frame_idx == num_frames - 1:
            elapsed = time.time() - t0
            print(f"  Rendered {frame_idx + 1}/{num_frames} frames ({elapsed:.1f}s)...")

    proc.stdin.close()
    stderr_out = proc.stderr.read().decode('utf-8')
    proc.wait()
    plt.close(fig)

    if proc.returncode != 0:
        print(f"FFmpeg error: {stderr_out}")
        return

    print(f"Successfully created MP4: {mp4_path} ({os.path.getsize(mp4_path) / 1024 / 1024:.2f} MB)")

    print(f"[4/4] Generating optimized looping GIF ({gif_path})...")
    gif_cmd = [
        'ffmpeg', '-y',
        '-i', mp4_path,
        '-vf', 'fps=15,scale=1280:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128:reserve_transparent=0[p];[s1][p]paletteuse=dither=bayer:bayer_scale=3',
        gif_path
    ]
    subprocess.run(gif_cmd, check=True)
    print(f"Successfully created GIF: {gif_path} ({os.path.getsize(gif_path) / 1024 / 1024:.2f} MB)")
    print("\nAll LinkedIn video assets successfully updated in linkedin_post/!")


if __name__ == '__main__':
    main()
