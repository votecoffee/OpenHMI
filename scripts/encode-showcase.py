"""Encode the browser capture as a 20-second GIF and create the Windows icon."""
import argparse
from pathlib import Path
from PIL import Image

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('frames',type=Path)
args=parser.parse_args()
media=Path(__file__).resolve().parents[1]/'docs/media'
frames=[]
for path in sorted(args.frames.glob('*.png')):
    with Image.open(path) as source:
        frames.append(source.convert('RGB').resize((1080,840),Image.Resampling.LANCZOS).quantize(colors=128))
if len(frames)!=60: raise ValueError('Expected all 60 capture frames')
frames[0].save(media/'showcase.gif',save_all=True,append_images=frames[1:],duration=330,loop=0,optimize=True)
with Image.open(media/'logo.png') as logo:
    logo.save(media/'openhmi.ico',sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
with Image.open(media/'showcase.gif') as gif:
    total=0
    for index in range(gif.n_frames): gif.seek(index); total+=gif.info['duration']
    assert 15000<=total<=30000
    print(f'{gif.n_frames} frames, {total/1000:.1f} seconds, {(media/"showcase.gif").stat().st_size:,} bytes')
