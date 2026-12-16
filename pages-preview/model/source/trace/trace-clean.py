"""雙拾 · 枋湖校区地图。由原 trace-clean.py 整理成可独立运行的版本。
直接运行使用归档的二值蒙版。可选参数为原始尺寸、原始构图的无手写标注截图。
输出仅写到本目录下的 output 文件夹，保留原网站文件。
"""
from pathlib import Path
import argparse
import json
import cv2
import numpy as np

root = Path(__file__).resolve().parent
dist = root.parent / "pages-preview"
output = root / "output"
output.mkdir(exist_ok=True)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("screenshot", nargs="?", type=Path, help="原始无手写标注截图")
args = parser.parse_args()

if args.screenshot:
    src = args.screenshot
    img=cv2.imdecode(np.fromfile(str(src),dtype=np.uint8),1)[128:954,190:1424].astype(np.int16)
    b,g,r=cv2.split(img);mask=((r>225)&(r<248)&(abs(r-g)<3)&(abs(r-b)<5)).astype(np.uint8)*255
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_RECT,(7,7)))
    mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_RECT,(3,3)))
else:
    mask = cv2.imdecode(np.fromfile(str(root / "clean-gray-mask.png"), dtype=np.uint8), 0)
if mask is None or mask.shape != (826, 1234):
    raise ValueError("蒙版尺寸应为 1234 × 826。请核对输入图。")
contours,hier=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
# Select visible campus buildings, including the rounded southern building.
boxes={(492,610,628,146),(316,252,492,211),(488,431,318,146),(766,46,86,162),(160,225,130,63),(24,399,122,53),(488,712,121,41),(162,396,122,56),(172,319,112,55),(33,316,111,62),(181,60,92,37)}
def point(x,y):return 60+x*1080/1234,55+y*760/826
def path(c):
 c=cv2.approxPolyDP(c,4.0,True).reshape(-1,2).astype(float)
 for axis in (0,1):
  parent=list(range(len(c)))
  def find(a):
   while parent[a]!=a:a=parent[a]
   return a
  for i in range(len(c)):
   j=(i+1)%len(c); dx=abs(c[i,axis]-c[j,axis]); dy=abs(c[i,1-axis]-c[j,1-axis])
   if dy>12 and dx<min(9,dy*.18):parent[find(i)]=find(j)
  snapshot=c[:,axis].copy()
  for i in range(len(c)):
   group=[snapshot[j] for j in range(len(c)) if find(j)==find(i)]
   c[i,axis]=sum(group)/len(group)
 pts=[point(x,y) for x,y in c]
 return 'M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in pts)+' Z'
shapes=[]
for c in contours:
 if cv2.boundingRect(c) in boxes:shapes.append(path(c))
# The westmost canteen and north-west dorm cross a screen edge connected to the road.
def roi_path(x,y,w,h):
 cut=mask[y:y+h,x:x+w];cs,_=cv2.findContours(cut,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
 if cs:
  c=max(cs,key=cv2.contourArea)+np.array([[[x,y]]]);return path(c)
for roi in [(35,48,125,145),(35,225,123,73),(535,7,210,148)]:
 s=roi_path(*roi)
 if s:shapes.append(s)
p=dist/'map-data.js';d=json.loads(p.read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 870" role="img" aria-labelledby="plan-title plan-desc"><title id="plan-title">双十枋湖校区校园平面图</title><desc id="plan-desc">依据用户提供无文字地图图像描绘建筑灰色轮廓并保留圆形建筑，具体尺寸以实地校对为准。</desc>', '<rect x="60" y="55" width="1080" height="760" fill="#e8ebdf" stroke="#9ca98f" stroke-width="2"/>']
# The running track is a separate image contour; the inner grass is decorative.
x,y=point(844,138);x2,y2=point(1110,566)
svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{x2-x:.1f}" height="{y2-y:.1f}" rx="{(x2-x)/2:.1f}" fill="#bd8a72"/>')
svg.append(f'<rect x="{x+24:.1f}" y="{y+56:.1f}" width="{x2-x-48:.1f}" height="{y2-y-112:.1f}" rx="15" fill="#afc2a4" stroke="#e8ebdf" stroke-width="3"/><path d="M{x+24:.1f} {(y+y2)/2:.1f}H{x2-24:.1f}" stroke="#e8ebdf" stroke-width="2"/>')
# Buildings are extracted from the unannotated screenshot rather than invented boxes.
svg.append('<g fill="#c8cfbf" stroke="#7d9079" stroke-width="2" stroke-linejoin="round">'+''.join('<path d="'+v+'"/>' for v in shapes)+'</g>')
# Round classroom: visible left outline in source is partly covered by the map POI.
cx,cy=point(570,425); svg.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="34" ry="38" fill="#c8cfbf" stroke="#7d9079" stroke-width="2"/>')
# The island and pond follow the visible blue area; the irregular inner cutout is preserved.
svg.append('<path d="M 350 556 Q 360 525 390 523 Q 450 505 470 540 Q 484 560 479 599 L 475 638 Q 447 655 394 654 L 364 655 Q 344 635 344 611 L 344 578 Q 344 564 350 556 Z M 385 600 Q 380 578 391 566 Q 403 555 421 558 Q 442 563 446 584 Q 452 604 441 618 Q 430 631 410 628 Q 387 626 385 600 Z" fill="#b5cbc3" fill-rule="evenodd" stroke="#91aba1" stroke-width="2"/>')
# Sports courts are schematic; detailed line markings are not present in the source.
svg.append('<path d="M350 92 H524 V222 H350 Z M930 82 H1090 V190 H930 Z M68 505 H278 V770 H68 Z" fill="none" stroke="#abb7a0" stroke-width="2" stroke-dasharray="6 5"/>')
svg.append('<text x="600" y="33" text-anchor="middle" fill="#354a3d" font-family="Microsoft YaHei" font-size="19">枋湖 · 校园影像地图</text><text x="600" y="848" text-anchor="middle" fill="#7c8275" font-family="Microsoft YaHei" font-size="13">依据同学提供的地图描绘 · 地点仍可继续校对</text>')
svg.append('<g transform="translate(1100 92)"><path d="M0 20 V-18 M-6 -8 L0 -20 L6 -8" fill="none" stroke="#354a3d" stroke-width="2"/><text y="-29" text-anchor="middle" fill="#354a3d" font-size="12">N</text></g></svg>')
d['svg']=''.join(svg)
d['note']='依据同学提供的无字地图提取灰色建筑轮廓；圆形教室部分被地图标记遮挡，按可见轮廓补绘。场地虚线为示意，不代表实际划线。'
# Place the circular classroom at the circle rather than on an unrelated building.
for p0 in d['places']:
 if p0['id']=='circular':p0.update(x=round(cx/12,3),y=round(cy/8.7,3))
(output/'map-data.js').write_text('window.MAP_DATA='+json.dumps(d,ensure_ascii=False)+';\n',encoding='utf8')
labels=[]
for a in d['places']:
 if a.get('x') is None or a.get('y') is None: continue
 x=a['x']*12;y=a['y']*8.7;n=a['name'];w=max(70,len(n)*17+24)
 labels.append(f'<g><rect x="{x-w/2}" y="{y-16}" width="{w}" height="32" rx="16" fill="#f7f5ef" stroke="#99a58e"/><text x="{x}" y="{y+5}" text-anchor="middle" fill="#263d36" font-family="Microsoft YaHei" font-size="15">{n}</text></g>')
(output/'fanghu-plan.svg').write_text(d['svg'].replace('</svg>',''.join(labels)+'</svg>'),encoding='utf8')

(output / 'base.svg').write_text(d['svg'], encoding='utf8')
print('Extracted buildings:', len(shapes))
print('Map labels:', len(labels))
print('Output:', output)
