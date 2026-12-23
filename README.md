# 明鉴 · 考场人证核验

[![桌面端自动测试](https://github.com/nawei123/mingjian-exam/actions/workflows/test.yml/badge.svg)](https://github.com/nawei123/mingjian-exam/actions/workflows/test.yml)

课程实验项目。电脑本地运行 FastAPI、SQLite、RapidOCR 和 ONNX Runtime，手机通过浏览器扫码采集。仓库不含真实考生资料、演示证件、模型权重或核验记录。

## 启动

下载并解压源码，在可写的本地目录运行。使用 64 位 Python 3.11，首次安装需要联网下载 Python 依赖及约 15 MB 的模型包，无需 IDE。请先核对下方模型使用条件。

| 环境 | 启动方式 |
| --- | --- |
| Windows | 安装带 py 启动器的 Python 3.11，双击 start.bat 或运行 `py -3.11 start.py` |
| macOS | 安装 Python 3.11，运行 `python3.11 start.py` 或 `sh start.command` |
| Linux 桌面 | 安装 Python 3.11、venv、OpenGL 和 GLib 运行库，运行 `python3.11 start.py` |

保持终端开启，访问 [本机页面](http://127.0.0.1:18764/)。按 Ctrl+C 停止。同机存在运行中的旧版明鉴时会打开该实例，测试新版本前请先停止旧服务。下载模型失败时，可手动从 [InsightFace v0.7](https://github.com/deepinsight/insightface/releases/tag/v0.7) 的 buffalo_sc.zip 提取 det_500m.onnx 和 w600k_mbf.onnx 到 models 目录。启动器核对 SHA-256。

## 使用步骤

1. 在考试管理创建场次，进入考生管理，登记考号、姓名及获授权的单人正脸照片。首次启动名单为空。
2. 在实时核验拍摄或上传证件正面与现场照。系统按 OCR 姓名查询当前场次，对登记照、现场照、证件头像两两比对。重名、模糊或缺失信息需人工复核。百分制评分由余弦相似度分段转换，不是身份概率。
3. 在手机核验中生成配对码。电脑和手机应在同一受信任私人网络，允许本地防火墙放行对应进程。用 iOS Safari 或 Android Chrome 扫码，按提示拍照或上传。配对有效期 20 分钟，刷新后重新扫码。电脑侧栏或窄屏底栏可查看最新结果，记录页可复核和导出。
4. 人脸搜索、双人脸比对和特征分析仅供测试，不写入正式核验记录。

## 验证与限制

GitHub Actions 在 Windows、macOS、Ubuntu 上安装依赖，校验模型，检查前端脚本语法、模型推理、空白图片处理、配对、Excel 导出及服务接口。手动复测请先停止服务，安装 Node.js 和 Python 依赖，运行 `python models_setup.py` 和 `python smoke.py`。测试使用内存数据库。手机浏览器、摄像头权限、不同 CPU 架构和校园网络需要另行实测。

仅供获授权的教学研究。无活体检测和证件真伪鉴别，不能单独作出准入决定。手机载入页使用 HTTP，后续消息使用 TweetNaCl.js 和 PyNaCl 加密，仅在可信私网使用，勿向公网开放。SQLite 数据和备份未加密，请限制访问并定期清理。不得提交照片、证件、数据库或导出表格到公开仓库。

模型由 [InsightFace](https://github.com/deepinsight/insightface) 提供，预训练模型使用受其许可限制，商业或实际部署前请另行确认授权。前端包含 [TweetNaCl.js](https://github.com/dchest/tweetnacl-js) 的 nacl-fast.min.js，沿用其公共领域声明。其他依赖遵循各自许可。
