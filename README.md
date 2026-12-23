<div align="center">

# 明鉴 · 考场人证核验

**手机采集，电脑核验。用三张照片，核对一名考生。**

[![Desktop](https://github.com/nawei123/mingjian-exam/actions/workflows/test.yml/badge.svg)](https://github.com/nawei123/mingjian-exam/actions/workflows/test.yml)
![Python 3.11](https://img.shields.io/badge/Python-3.11-345ACC?style=flat-square)
![ONNX Runtime](https://img.shields.io/badge/ONNX_Runtime-CPU-5946BF?style=flat-square)
![SQLite](https://img.shields.io/badge/SQLite-Local-087E76?style=flat-square)

[下载源码](https://github.com/nawei123/mingjian-exam/archive/refs/heads/main.zip)　·　[快速启动](#快速启动)　·　[手机配对](#手机配对)　·　[核验原理](#核验原理)　·　[常见问题](#常见问题)

</div>

![明鉴工作台，展示考场、核验进度、待复核人数与考务操作](docs/dashboard.png)

<p align="center"><sub>工作台实拍 · 使用虚构的演示记录，首次启动时名单为空</sub></p>

明鉴是一套用于教学实验的本地 Web 应用。监考老师可以拿着手机逐一拍摄证件和现场人脸，电脑端同步显示核验结果。负责复核的老师可以按姓名或考号查找记录，查看每一组比对分数，导出本场 Excel。

模型在电脑上运行，手机只需浏览器。首次安装需要联网，完成后可在受信任的局域网内使用，无需云端识别接口。

## 快速启动

先安装 **64 位 Python 3.11**，再[下载并解压项目](https://github.com/nawei123/mingjian-exam/archive/refs/heads/main.zip)。请将项目放在可写且不会自动同步到云端的目录。启动前请阅读[数据与授权](#数据与授权)。

| 平台 | 启动方式 | 环境准备 |
| --- | --- | --- |
| Windows | 双击 `start.bat` 或运行 `py -3.11 start.py` | 安装 Python 时启用 py 启动器 |
| macOS | 在项目目录运行 `sh start.command` | 确保终端能运行 `python3.11` |
| Linux 桌面 | 在项目目录运行 `python3.11 start.py` | 安装 venv、OpenGL 和 GLib 运行库 |

启动器会创建独立环境、安装依赖，并下载约 15 MB 的人脸模型包。校验通过后，浏览器会打开 [本机工作台](http://127.0.0.1:18764/)。使用期间保持终端开启，结束时按 `Ctrl+C`。

### 第一次核验

1. **建立场次**　在「考试管理」填写考试名称、考场和时间，确认右上角选中了对应场次。
2. **录入考生**　在「考生管理」填写考号、姓名，上传一张获授权的单人正脸登记照。
3. **拍摄两张照片**　在「实时核验 → 人证核验」拍摄证件正面和现场人脸，点击「开始核验」。系统自动读取姓名并查找本场名单。
4. **查看结果**　先看登记照与现场照的主比对，再看证件头像的两项交叉比对。遇到异常或信息不完整，在「核验记录」中人工复核。

> [!TIP]
> 只想试试模型？进入「双人脸比对」，上传两张获授权的照片即可。无需创建名单，也无需上传身份证。

## 手机配对

| 电脑端 | 手机端 |
| --- | --- |
| 连接受信任的私人网络，打开「手机核验」，生成配对码。 | 接入同一网络，扫码后用 Safari 或 Chrome 打开。 |
| 收起配对窗口，继续查看工作台或核验记录。 | 拍摄证件正面与单人正脸，点击「开始核验」。 |
| 侧栏显示最新结果。点击查看详情，或在记录页筛查异常。 | 确认已收到结果，再清空并核验下一位。 |

电脑页面在前台时约每 **1.5 秒**检查一次新结果。配对绑定当前场次，有效期 **20 分钟**。切换场次、手机刷新页面或配对过期后，需要重新扫码。

## 核验原理

系统先用证件姓名在当前场次定位登记记录，再判断三张照片是否一致。姓名重名时交由人工确认，不自动挑选其中一人。

```mermaid
flowchart LR
    ID["证件正面"] --> OCR["OCR 读取姓名"]
    OCR --> DB{"本场唯一匹配？"}
    DB -->|否| R["人工核对名单"]
    DB -->|是| A["A · 登记照"]
    B["B · 现场照"] --> AB["主比对 A ↔ B"]
    A --> AB
    ID --> C["C · 证件头像"]
    C --> X["交叉比对 A ↔ C、B ↔ C"]
    A --> X
    B --> X
    AB --> OUT["综合评价"]
    X --> OUT
```

**如何读分数？** SCRFD 定位人脸及五个关键点，系统将人脸对齐到 112 × 112 像素，再用 MobileFaceNet 提取 512 维特征。后台使用归一化向量的余弦相似度判定，页面将其分段转换为百分制匹配评分。**90 分不代表有 90% 的概率是本人。** 如果证件头像无法提取，即使主比对分数很高，仍需复核。

### 四种使用模式

| 模式 | 输入 | 输出 | 写入核验记录 |
| --- | --- | --- | :---: |
| **人证核验** | 登记照、现场照、证件正面 | 姓名检索、三组评分、综合评价 | 是 |
| **人脸搜索** | 一张人脸照片 | 当前场次的候选人或未匹配提示 | 否 |
| **双人脸比对** | 两张照片 | 匹配评分与判定 | 否 |
| **特征分析** | 一张照片，可添加参照图 | 关键点、对齐图、质量评分和可选的匹配评分 | 否 |

## 常见问题

<details>
<summary><strong>模型下载失败，能手动安装吗？</strong></summary>

从 [InsightFace v0.7](https://github.com/deepinsight/insightface/releases/tag/v0.7) 下载 <code>buffalo_sc.zip</code>，将 <code>det_500m.onnx</code> 与 <code>w600k_mbf.onnx</code> 放入项目根目录的 <code>models/</code>。重新启动，程序会按仓库内的 SHA-256 清单验证文件。

</details>

<details>
<summary><strong>浏览器打不开，或者打开了旧版本？</strong></summary>

确认启动终端仍在运行且安装已完成。访问 http://127.0.0.1:18764/ 。启动器检测到已有明鉴服务时会复用该实例。切换版本前先停止旧服务，再从新目录启动。

</details>

<details>
<summary><strong>电脑能打开，手机为什么连不上？</strong></summary>

手机应使用配对二维码中的地址。手机上的 127.0.0.1 指向手机自身。确认两台设备在同一私人网络、网络允许设备互访，且电脑防火墙允许该程序在私人网络接收连接。不要关闭防火墙或把服务暴露到公网。

</details>

<details>
<summary><strong>如何批量导入与备份？</strong></summary>

Excel 前两列依次为「考号」「姓名」，考号按文本保存以保留前导零。照片文件名与考号对应，例如 <code>001.jpg</code>。在考生管理中选择名单与照片，核对导入结果。系统设置中的备份会覆盖本目录已有的 <code>backup.sqlite</code>，请先妥善保存旧备份。

</details>

## 开发与测试

| 模块 | 代码入口 | 职责 |
| --- | --- | --- |
| 识别 | [vision.py](vision.py) · [lab.py](lab.py) | OCR、人脸对齐、特征提取与搜索 |
| 业务 | [core.py](core.py) · [server.py](server.py) | FastAPI、场次管理、判定与 SQLite 存储 |
| 手机协同 | [pairing.py](pairing.py) · [phone.html](phone.html) | 限时配对、采集与加密回传 |
| 工作台 | [index.html](index.html) · [lab.js](lab.js) | 核验、复核、记录与评分展示 |

[GitHub Actions](https://github.com/nawei123/mingjian-exam/actions/workflows/test.yml) 在 Windows、macOS 和 Ubuntu 上检查依赖安装、模型推理、前端脚本语法、空白图处理、配对、Excel 导出及服务接口。自动测试不覆盖所有摄像头、移动设备和现场网络。

本地复测时先停止正在运行的服务，安装 Node.js，在已激活的 Python 3.11 虚拟环境中执行以下命令。测试使用内存数据库。

```bash
python -m pip install -r requirements.txt
python models_setup.py
python smoke.py
```

## 数据与授权

> [!IMPORTANT]
> 本项目仅供获授权的教学研究。系统不检测活体，也不验证证件真伪。入场决定须由监考人员结合证件原件和现场情况作出。

- **数据保护**　仓库不含真实考生资料、证件、模型权重或核验记录。运行时的 SQLite 数据库和备份未加密。请限制本机访问，按需清理照片、数据库、备份和导出表格，勿提交到公开仓库。
- **网络边界**　手机页面通过 HTTP 加载，后续消息使用 TweetNaCl.js 与 PyNaCl 加密。仅在可信私人网络使用，请勿转发配对码。
- **第三方许可**　预训练模型来自 [InsightFace](https://github.com/deepinsight/insightface)，商业使用或实际部署前须另行核对授权。前端使用 [TweetNaCl.js](https://github.com/dchest/tweetnacl-js)，沿用其公共领域声明。其他依赖遵循各自许可。
