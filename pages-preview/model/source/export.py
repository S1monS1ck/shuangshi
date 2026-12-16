"""雙拾 | 枋湖校区，导出适合建模的平面轮廓。
Python 3.12：python -m pip install "shapely>=2.1" ezdxf
运行 python export.py。输入 pages-preview/map-data.js，输出至本文件旁的 output 目录。
仅针对随附的原版 SVG 结构。坐标是截图相对单位，未标定实际长度。
"""
from pathlib import Path
from collections import OrderedDict
import xml.etree.ElementTree as ET
import json, csv, math, re
import shapely as shp
from shapely.geometry import Polygon, Point, box
from shapely.geometry.polygon import orient
from shapely.affinity import affine_transform, scale
from shapely.ops import unary_union
import ezdxf

base=Path(__file__).resolve().parent
data=json.loads((base/'pages-preview/map-data.js').read_text('utf8').split('=',1)[1].strip().rstrip(';'))
svg=ET.fromstring(data['svg'])
W,H=1234,826
SX,SY=W/1080,H/760
# 把网页画布中 x=60..1140, y=55..815 的矩形还原到原裁图，Y 轴向上。
def world(poly):
    return orient(shp.set_precision(affine_transform(poly,[SX,0,0,-SY,-60*SX,815*SY]),0.00001),1)
def points(poly):
    return list(poly.exterior.coords)[:-1]
def read_path(node):
    return Polygon([(float(x),float(y)) for x,y in re.findall(r'[ML]([\d.]+) +([\d.]+)',node.get('d'))])
def xy(x,y):
    return (x-60)*SX,(815-y)*SY
# 图形对应地名区域。暂不把摄影标记当作独立建筑的中心。
index=[
 (12,'Canteen','食堂区域'),
 (10,'Staff','教职工宿舍区域'),
 (13,'Dorm_A','宿舍区 · 上排左'),
 (9,'Dorm_B','宿舍区 · 上排右'),
 (7,'Dorm_C','宿舍区 · 中排左'),
 (6,'Dorm_D','宿舍区 · 中排右'),
 (4,'Dorm_E','宿舍区 · 下排左'),
 (5,'Dorm_F','宿舍区 · 下排右'),
 (14,'Gym','体育馆区域'),
 (11,'Pool','游泳馆区域'),
 (8,'Academic_A','图书馆、实验楼与高一一带'),
 (15,'Round','圆形教室 · 补绘'),
 (3,'Academic_B','高三、高二一带'),
 (2,'South','艺术楼至梦飞音乐厅一带'),
 (1,'Admin','行政楼区域')]
raw=[read_path(p) for p in svg.find('./{*}g')]
assert len(raw)==14
el=svg.find('./{*}ellipse')
cx,cy,rx,ry=[float(el.get(k)) for k in ('cx','cy','rx','ry')]
raw.append(scale(Point(cx,cy).buffer(1,quad_segs=18),rx,ry))
buildings=OrderedDict()
labels={}
for i,(n,code,label) in enumerate(index,1):
    name=f'B{i:02d}_{code}'
    buildings[name]=world(raw[n-1])
    labels[name]=label
# 保留圆形教室的覆盖范围。沿重叠边界裁开 B11，并把接点同步到 B12。
aa,bb=buildings['B11_Academic_A'],buildings['B12_Round']
buildings['B11_Academic_A']=orient(aa.difference(bb),1)
buildings['B12_Round']=orient(bb.intersection(aa.union(bb)),1)
assert all(p.is_valid and p.geom_type=='Polygon' and len(p.interiors)==0 and p.exterior.is_ccw for p in buildings.values())
whole=unary_union(list(buildings.values()))
assert abs(sum(p.area for p in buildings.values())-whole.area)<0.001
assert unary_union([world(p) for p in raw]).symmetric_difference(whole).area<0.01

# 圆角跑道、内场和湖岸曲线折线化。球场沿用原图的示意范围。
def rounded(rect):
    x,y,w,h,r=[float(rect.get(k)) for k in ['x','y','width','height','rx']]
    coords=[]
    for a,b,start in [(x+w-r,y+r,-90),(x+w-r,y+h-r,0),(x+r,y+h-r,90),(x+r,y+r,180)]:
        for i in range(19):
            angle=math.radians(start+5*i)
            coords.append((a+math.cos(angle)*r,b+math.sin(angle)*r))
    return world(Polygon(coords))
def curve(path):
    tokens=iter(re.findall(r'[LQ]|-?\d+(?:\.\d+)?',path))
    def vertex(): return float(next(tokens)),float(next(tokens))
    pts=[vertex()]
    for op in tokens:
        if op=='L':
            pts.append(vertex())
        else:
            assert op=='Q'
            a,b,c=pts[-1],vertex(),vertex()
            for i in range(1,9):
                t=i/8
                pts.append(tuple((1-t)**2*a[j]+2*t*(1-t)*b[j]+t*t*c[j] for j in (0,1)))
    return world(Polygon(pts))
outer,inner=[curve(k) for k in re.findall(r'M([^Z]+)Z',svg.find('./{*}path[@fill-rule="evenodd"]').get('d'))]
assert outer.contains(inner)
track,lawn=map(rounded,svg.findall('./{*}rect')[1:3])
assert track.contains(lawn)
fields=[world(box(*map(float,k))) for k in re.findall(r'M(\d+) (\d+) H(\d+) V(\d+) H\d+ Z',svg.find('./{*}path[@stroke-dasharray]').get('d'))]
assert len(fields)==3
site=OrderedDict(zip(['S01_Track','S02_Infield','S03_Basketball','S04_Volleyball','S05_Pickleball','W01_Lake','W02_Island','REF_Frame'],[track,lawn,*fields,outer,inner,box(0,0,W,H)]))
labels.update(dict(zip(site,['跑道外缘','内场','篮球场','排球场','匹克球场','湖岸','湖心岛','裁图框，非校界'])))
all_geo={**buildings,**site}
assert all(box(0,0,W,H).covers(p) and p.is_valid for p in all_geo.values())

def pathstr(poly):
    return 'M'+' L'.join(f'{x:.5f} {H-y:.5f}' for x,y in points(poly))+' Z'
def export(dst):
    dst.mkdir(parents=True,exist_ok=True)
    # 单位未标定，DXF 每个轮廓一层，模型空间均在 Z=0。
    doc=ezdxf.new('R2000')
    doc.units=0
    doc.header['$MEASUREMENT']=1
    doc.header['$LUNITS']=2
    msp=doc.modelspace()
    for layer,poly in all_geo.items():
        color=8 if layer.startswith('REF') else (4 if layer.startswith('W') else (30 if layer.startswith('S') else (2 if layer.startswith('B12') else 3)))
        doc.layers.add(layer,color=color)
        msp.add_lwpolyline(points(poly),close=True,dxfattribs={'layer':layer})
    doc.set_modelspace_vport(height=H*1.22,center=(W/2,H/2))
    msp.dxf.extmin=(0,0,0)
    msp.dxf.extmax=(W,H,0)
    doc.header['$EXTMIN']=(0,0,0)
    doc.header['$EXTMAX']=(W,H,0)
    msp.dxf.limmin=(0,0)
    msp.dxf.limmax=(W,H)
    doc.saveas(dst/'Fanghu.dxf')
    # 按轮廓约束三角剖分，Y 向上。相邻块不共用索引，方便独立拉伸。
    obj=['# Shuangshi / Fanghu. Reference only. Y up, model plane XZ. Units uncalibrated.',
         '# Local coordinates: X_obj = X_dxf, Y_obj = 0, Z_obj = -Y_dxf.',
         '# Outline attribution: OpenStreetMap contributors https://www.openstreetmap.org/copyright']
    start=1
    for name,p in buildings.items():
        obj.extend(['',f'o {name}',f'g {name}'])
        coords=points(p)
        obj.extend(f'v {x:.5f} 0.00000 {-y:.5f}' for x,y in coords)
        idx={v:start+i for i,v in enumerate(coords)}
        triangles=shp.constrained_delaunay_triangles(p)
        assert abs(p.area-triangles.area)<0.001
        for tri in triangles.geoms:
            obj.append('f '+' '.join(str(idx[v]) for v in points(orient(tri,1))))
        start+=len(coords)
    (dst/'Buildings.obj').write_text('\n'.join(obj)+'\n',encoding='ascii')
    curves=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">','<title>雙拾 · 枋湖校区建筑轮廓</title>','<desc>Uncalibrated outlines. © OpenStreetMap contributors https://www.openstreetmap.org/copyright</desc>']
    for name,p in buildings.items():
        curves.append(f'<path id="{name}" d="{pathstr(p)}" fill="#42665b"/>')
    (dst/'Buildings.svg').write_text('\n'.join(curves+['</svg>']),encoding='utf8')
    with (dst/'Index.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['图层或对象名','区域参考','说明','顶点数','最小 X','最小 Y','最大 X','最大 Y'])
        for name,p in all_geo.items():
            kind='建筑轮廓' if name in buildings else '示意参照'
            if name.startswith(('B11','B13','B14')): kind='连通轮廓，待核实分栋'
            if name.startswith('B12'): kind='补绘椭圆，待实测'
            w.writerow([name,labels[name],kind,len(points(p)),*[f'{v:.3f}' for v in p.bounds]])
    with (dst/'Places.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['地名','原始ID','DXF X','DXF Y','说明'])
        for item in data['places']:
            if item['x'] is None: continue
            x,y=xy(item['x']*12,item['y']*8.7)
            w.writerow([item['name'],item['id'],f'{x:.3f}',f'{y:.3f}','网页地名标签，非测量点'])
if __name__=='__main__':
    export(base/'output')
