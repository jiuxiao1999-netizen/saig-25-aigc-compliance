# SAIG #25 · 墨以文化 AIGC 作品标识与版权自查工具

> 江岸区墨以文化 · T04 文化创意与内容 · 严格依据《人工智能生成合成内容标识办法》（2025 年 9 月施行）与 **GB 45438-2025** 附录 E 规范打造。
> **红线承诺：本工具仅提供标识检测、合规追加补标与台账登记，绝不提供任何去除/抹除他人 AI 标识的功能。**

## 在线演示与本地启动

- **公网在线演示（已部署运行）**：http://159.75.230.199:8765
  - 健康检查：`GET http://159.75.230.199:8765/health`
  - 公开演示环境采用共享演示台账、未配置用户认证，请勿上传敏感资料或登记真实个人隐私信息。
- **本机一键启动**（推荐 Python 3.12）：
  ```bash
  ./start.sh
  # 访问 http://127.0.0.1:8765
  ```
  - 首次安装需 pip 网络或本地缓存；macOS 可用 Swift 编译 `vision.swift` 启用 Apple Vision OCR，Linux 默认使用 RapidOCR。
  - Linux 显式补标需安装 Noto Sans CJK 字体，或通过环境变量 `CJK_FONT` 指定中文字体路径。

## 四关合规核验 + 双档扫描模式

支持批量拖放上传（单批最多 20 张、单图 ≤18 MiB / 2400 万像素，覆盖 JPEG / PNG / WebP，支持追加保留当前列表），并提供 **普通极速** 与 **增强深度** 两档模式：

1. **第 1 关 · 显式角标 OCR**：`OCR_BACKEND` 支持 `auto` / `vision` / `rapidocr`（macOS 优先 Apple Vision，Linux 使用 RapidOCR）。对全图、四角及上下边缘 7 区核查中英文 AI 标识关键词、边缘定位、字高占比（≥5%）与置信度；普通模式命中合规角标即早停提速，增强模式强制全 7 区深扫。
2. **第 2 关 · 隐式元数据与官方 C2PA 验签**：完整解析与写入 **GB 45438-2025** 附录 E 七字段（`Label` / `ContentProducer` / `ProduceID` / `ReservedCode1` / `ContentPropagator` / `PropagateID` / `ReservedCode2`）、主流 AI 工作流块（ComfyUI / Stable Diffusion）与相机 EXIF；集成官方 `c2pa-python 0.39.1` 独立子进程离线核验签名与内容完整性（不依赖远程取证；样图 07 为未签名模拟声明，15/16 含模拟相机数据）。
3. **第 2.5 关 · 仅追加合规补标与抗压缩像素盲水印**：仅在图片副本上追加标识（保留原件，不覆盖删除已有记录）。支持底边扩展显式补标、七字段隐式元数据写入与字节级偏移回读校验（PASS）；可选在 8×8 亮度块 DCT 系数中冗余嵌入 `MY25` + 作品编号摘要 + CRC32 低 24 位，支持一键 **JPEG 75 模拟压缩读回验证**。
4. **第 3 关 · 本地像素取证 + 云端视觉法证联动**：
   - 本地集成频域/平滑度/噪声残差统计 + 可选 `Smaug-AI-Image-Detector` ONNX 底层像素取证模型（放置于 `models/smaug_ai_detector.onnx`，不随仓库提交，缺失时自动降级）。
   - 云端复核兼容 OpenAI 接口（默认指向阿里云百炼 `qwen4-max`，可通过 `VLM_BASE_URL` / `VLM_MODEL` / `VLM_API_KEY` / `DASHSCOPE_API_KEY` 配置）。默认仅对前三关均无标的图片发送缩略图，页面可随时关闭联网复核；内置单 IP 每分钟 30 次上传、每小时 15 次视觉调用、北京时间每日 `VLM_DAILY_LIMIT=200` 熔断（`data/limits.db` 24 小时滚动清理），无密钥或超限时自动回退离线结论。

## 版权素材来源台账与导出

- 内置 SQLite 版权台账（`data/registry.db`），支持登记每件作品的编号、名称、来源类型、模型平台、创作说明、授权凭证、显隐式标识状态、自查结论与 SHA-256 摘要，支持检索、编辑、删除。
- 一键导出 **Excel（`.xlsx`，含配色表头、冻结首行、筛选与状态高亮）** 与 **CSV（UTF-8 BOM）**，自动转义 `=` / `+` / `-` / `@` 前缀防止表格公式注入。

## 验收结果与关键截图

- **自动化单测**：全新虚拟环境安装 `deploy/requirements.txt` 后运行 `OCR_BACKEND=rapidocr python -m pytest -qs`，核心单测、C2PA 签名测试、四关升级与限流测试全绿通过。
- **样图实测**：内置 20 张江岸文创测试样图（含显式标、隐式标、混合标、干扰词与无标样本），显式检测 **20/20**（干扰词零误报）、隐式检测 **20/20**、补标后 JPEG 75 压缩像素盲水印读回 **20/20**。
- **一页项目说明**：见 [`docs/SAIG_25_一页说明.pdf`](docs/SAIG_25_一页说明.pdf) 与 [`docs/一页项目说明.md`](docs/一页项目说明.md)。

| 截图 | 说明 |
| :--- | :--- |
| [`01_batch_audit_overview.png`](docs/screenshots/01_batch_audit_overview.png) | 批量 20 图自查总览、分类筛选与四关统计 |
| [`02_explicit_watermark_evidence.png`](docs/screenshots/02_explicit_watermark_evidence.png) | 显式 AI 角标定位框、字高占比与置信度证据 |
| [`03_implicit_c2pa_detection.png`](docs/screenshots/03_implicit_c2pa_detection.png) | GB 45438-2025 隐式字段与 C2PA 声明解析抽屉 |
| [`04_write_and_readback_verify.png`](docs/screenshots/04_write_and_readback_verify.png) | 合规补标写入、字节级回读 PASS 与 JPEG 75 盲水印验证 |
| [`05_copyright_registry_export.png`](docs/screenshots/05_copyright_registry_export.png) | 作品版权来源台账管理与 Excel/CSV 一键导出 |

## 服务器部署说明

`deploy/` 目录提供空密钥配置样例（`config.example`）、依赖清单（`requirements.txt`）与 `systemd` 服务模板（`saig-25-aigc-compliance.service`）。公网模式使用 Waitress 运行 Flask，`.env` 权限建议 `0600`，禁止将密钥与运行态数据提交至代码仓库。
