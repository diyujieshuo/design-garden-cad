# Design Garden CAD · 园林建筑设计与制图

一份可安装的 AI Skill，一套可以单独运行的 Python 出图脚本。输入场地、房间、开口、树木和桌椅数据，生成三张 A3 图纸、可编辑 DXF、概念 OBJ 与指标表。

**English** · A landscape architecture skill with a runnable pavilion example. One JSON file drives layered DXF, three A3 layouts, SVG previews, a metric OBJ and a quantity report. All examples use synthetic data.

[工作流](skills/design-garden-cad/SKILL.md) · [参数定义](skills/design-garden-cad/references/project.md) · [样例输入](skills/design-garden-cad/assets/pavilion.json) · [MIT 许可](LICENSE)

![虚构茶亭的室内布置与面积表](previews/02_PLAN.svg)

[总平面与指标](previews/01_SITE.svg) · [南立面及剖面](previews/03_VIEWS.svg)

## 在 AI 助手中使用

将 [skills/design-garden-cad](skills/design-garden-cad) 整个目录复制到支持 SKILL.md 的助手的技能目录，保留其下的脚本和资料。例如，在 Codex 项目中放入 `.agents/skills/design-garden-cad/`。重新打开工作会话后可输入下列请求。

> 使用 $design-garden-cad 读取这份设计任务书，保留已有的场地边界和树木。先核对面积、席位和出入口，再交付总平面、家具平面、立剖面、模型以及三页 A3 概念图。请列出需要现场确认的假设。

任务书解析、方案判断、分析图和渲染由助手结合项目资料与可用工具处理。独立脚本只读取结构化参数，不直接解析任务书。

## 在本地运行

安装 Python 3.10 或更高版本。下载仓库并解压，进入仓库根目录，建议使用独立虚拟环境。

```sh
python -m venv .venv
```

macOS 和 Linux 执行 `source .venv/bin/activate`。Windows PowerShell 执行 `.venv\Scripts\Activate.ps1`。随后执行以下命令。

```sh
python -m pip install -r skills/design-garden-cad/scripts/requirements.txt
python skills/design-garden-cad/scripts/build.py skills/design-garden-cad/assets/pavilion.json output
```

输出目录必须尚未存在。再次出图可用 `output-v2`。如需嵌入中文字体，在命令末尾追加 `--font path/to/authorized.ttf`，请选择允许嵌入的中文 TrueType 字体。默认 PDF 使用中文 CID 字体映射。

| 输出 | 说明 |
|---|---|
| `garden.dxf` | 毫米模型空间与三张 A3 布局，标注由可编辑文字和线段组成 |
| `sheets.pdf` | 总平面、家具平面、南立面与剖面，按 A3 原尺寸打印 |
| `garden.obj` | 米制、Y 向上，含体量、墙洞、简化桌椅和铺装 |
| `metrics.json` | 面积、席位、地坪水位差、估算绿地率 |
| `01_SITE.svg` 等 | 与图册同步的三张矢量图 |

## 改一个参数试试

把示例复制到本地的 `private/` 目录。将 `tables` 中第一桌的席位从 4 改成 2。保持目标为 28 时程序会报席位不符。若新目标确实是 26，更新 `targets.seats` 后用新的输出目录重跑。检查桌椅、净面积表和模型是否同步变化。

脚本检查房间重叠与覆盖、门洞连接、桌椅与墙体及门口包络、树冠与硬景冲突、出图比例和输入的数值目标。步道重叠只扣一次。未录入的非绿地会使绿地率估算偏高。

## 适用范围

示例为虚构的林泉茶亭，48 × 36 m 场地、200 m² 单层建筑、28 席。脚本支持矩形场地、矩形双坡屋顶单体和正交房间。曲线地形、多栋建筑、异形体量与真实渲染需要另建专项几何，参见[扩展流程](skills/design-garden-cad/references/workflow.md)。

出图属于方案表达。材料、结构、通行、场地高程和当地规范仍需专业复核。树冠只在总图表达，门扇、卫生设备与施工节点需要深化。文档及示例不含真实项目文件、真实身份或外部素材。请在分享前检查图签、路径、元数据和授权范围。

## 测试

```sh
python -m unittest discover -s tests -v
```

Tests cover geometry, constraints, drawing scales, file round trips and the existing-output guard. The generator runs locally without API keys.
