# 雙拾 · 枋湖校区建模参考包

[在线预览](https://s1mons1ck.github.io/shuangshi/model/) · [完整 ZIP](https://s1mons1ck.github.io/shuangshi/model/fanghu.zip) · [读取 JSON](https://s1mons1ck.github.io/shuangshi/model/model.json) · [建模说明](guide.txt)

厦门双十中学枋湖校区的学生影像项目。按下图编号查看建筑轮廓。实际比例、正北方向与高度尚未标定。

![枋湖校区建筑编号图](overview.png)

## 选择文件

| 文件 | 用法 |
| --- | --- |
| [Fanghu.dxf](Fanghu.dxf) | 23 条闭合多段线，每条单独一层。B 为建筑、S 为运动场地、W 为水域参考，REF_Frame 为截图范围。 |
| [Buildings.obj](Buildings.obj) | 15 个建筑平面，导入时按对象拆分，Y 轴向上。需自行设定层高和拉伸。 |
| [Buildings.svg](Buildings.svg) / [Plan.png](Plan.png) | 无标注建筑路径与配准底图。 |
| [Index.csv](Index.csv) / [Places.csv](Places.csv) | 轮廓编号和 21 个地点标签的位置。 |
| [model.json](model.json) | 每条轮廓的顶点、中文名、图层编号和地点标注，可直接解析。 |
| [网站原图](../assets/fanghu-plan.svg) | 带地名的网页版本。请用 Plan.png 对齐建模文件。 |

## 直接读取

```python
import json
from urllib.request import urlopen

url = "https://s1mons1ck.github.io/shuangshi/model/model.json"
with urlopen(url, timeout=20) as response:
    data = json.load(response)
buildings = [p for p in data["outlines"] if p["category"] == "building"]
print(len(buildings), buildings[0]["id"], buildings[0]["points"][:3])
```

范围为 1234 × 826 个相对单位，原点在左下角，向右为 X 正方向，向上为 Y 正方向。每个顶点写作 `[x, y]`，闭合轮廓不重复首点。OBJ 采用 `[x, 0, -y]`。部分轮廓合并了多栋楼和连廊，B12 圆形教室为补绘。建模时请先用实测距离校准。

## 重建文件

下载完整 ZIP，或在仓库中进入本目录。使用 Python 3.12 在仓库内运行以下命令，可将 DXF、OBJ、SVG 和两份 CSV 输出至 `source/output/`。

```sh
python -m pip install "shapely>=2.1" ezdxf
python source/export.py
```

若要从保存的二值蒙版重现网站原图，可安装 NumPy 和 OpenCV 后运行 [trace-clean.py](source/trace/trace-clean.py)。ZIP 中的两个脚本位于「04_地图源码」目录，按各自文件头的说明运行。

## 来源与许可

原创 Python 脚本采用 [MIT License](source/LICENSE)。照片、地图和模型资料的来源与适用范围见 [NOTICE](NOTICE.txt) 及[绘制依据](../MAP-SOURCES.md)。轮廓参考 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，相关 OSM 数据采用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。
