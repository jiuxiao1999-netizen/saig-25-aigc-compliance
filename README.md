# SAIG #25 · 墨以文化 AIGC 作品标识与版权自查工具

> **发单方**：江岸区墨以文化 ｜ **验收导师席**：T04 文化创意与内容（C 级 · 40 分） ｜ **参赛选手**：11 号
> **合规依据**：《人工智能生成合成内容标识办法》（2025 年 9 月施行）与 **GB 45438-2025** 附录 E
> **红线承诺**：本工具仅提供标识检测、副本合规追加补标与台账登记，**绝不提供任何去除/抹除他人 AI 标识的功能**。

[公网 HTTPS 在线演示](https://aigc.wcy0926lzy.com) · [一页说明 PDF](docs/SAIG_25_一页说明.pdf) · [版本记录 CHANGELOG](CHANGELOG.md) · [Releases 下载](https://github.com/jiuxiao1999-netizen/saig-25-aigc-compliance/releases)

---

## 一、核心界面预览

| 批量 20 图自查总览 | 显式角标 OCR 证据定位 |
| :---: | :---: |
| ![批量自查总览](docs/screenshots/01_batch_audit_overview.png) | ![显式角标定位](docs/screenshots/02_explicit_watermark_evidence.png) |
| **GB 45438 / C2PA 隐式元数据解析** | **合规补标、字节回读 PASS 与 JPEG 75 盲水印** |
| ![隐式元数据解析](docs/screenshots/03_implicit_c2pa_detection.png) | ![补标与盲水印验证](docs/screenshots/04_write_and_readback_verify.png) |

更多截图：[05 版权素材来源台账与 Excel/CSV 导出](docs/screenshots/05_copyright_registry_export.png)

---

## 二、快速体验与启动

### 方式 1：公网在线演示（无需安装，直接体验）
- **正式 HTTPS 入口**：**https://aigc.wcy0926lzy.com** （自动 Let's Encrypt HTTPS 证书，健康检查 `/health`；备用直连：`http://159.75.230.199:8765`）
- **说明**：公开演示环境使用共享演示台账、未配置用户认证，请勿上传涉密或个人隐私资料。

### 方式 2：本机一键启动（推荐 Python 3.12）
```bash
git clone https://github.com/jiuxiao1999-netizen/saig-25-aigc-compliance.git
cd saig-25-aigc-compliance
./start.sh
# 浏览器打开 http://127.0.0.1:8765
```
- 首次安装需 pip 网络或本地缓存；macOS 可用 Swift 编译 `vision.swift` 启用 Apple Vision OCR，Linux 默认使用 RapidOCR。
- Linux 显式补标需安装 Noto Sans CJK 字体，或通过 `CJK_FONT` 指定中文字体路径。

---

## 三、四关合规核验 + 双档扫描 + 版权台账

支持批量拖放上传（单批最多 20 张、单图 ≤18 MiB / 2400 万像素，覆盖 JPEG / PNG / WebP，支持追加保留当前列表），并提供 **普通极速** 与 **增强深度** 两档模式：

1. **第 1 关 · 显式角标 OCR**：`OCR_BACKEND` 支持 `auto` / `vision` / `rapidocr`（macOS 优先 Apple Vision，Linux 使用 RapidOCR）。对全图、四角及上下边缘 7 区核查中英文 AI 标识关键词、边缘定位、字高占比（≥5%）与置信度；普通模式命中合规角标即早停，增强模式强制全 7 区深扫。
2. **第 2 关 · 隐式元数据与官方 C2PA 验签**：完整解析与写入 **GB 45438-2025** 附录 E 七字段（`Label` / `ContentProducer` / `ProduceID` / `ReservedCode1` / `ContentPropagator` / `PropagateID` / `ReservedCode2`）、主流 AI 工作流块（ComfyUI / Stable Diffusion）与相机 EXIF；集成官方 `c2pa-python 0.39.1` 独立子进程离线核验签名与内容完整性。
3. **第 2.5 关 · 仅追加合规补标与抗压缩像素盲水印**：仅在副本上追加标识（保留原件、不删原有字段）。支持原图右下角（或左下角）2x 超采样磨砂胶囊显式补标（**保持原图宽高无损，不加底栏**，自适应亮暗底色与超长文案双行排版）、七字段写入与字节级偏移回读校验（PASS）；可选在 8×8 亮度块 DCT 系数中冗余嵌入 `MY25` + 作品编号摘要 + CRC32 低 24 位，支持一键 **JPEG 75 模拟压缩读回验证**。
4. **第 3 关 · 本地像素取证 + 云端视觉法证联动**：
   - 本地集成频域/平滑度/噪声残差统计 + 可选 `Smaug-AI-Image-Detector` ONNX 底层像素取证模型（放置于 `models/smaug_ai_detector.onnx`，不随代码仓提交，缺失时自动降级）。
   - 云端复核兼容 OpenAI 接口（默认指向阿里云百炼 `qwen4-max`，通过 `VLM_API_KEY` / `DASHSCOPE_API_KEY` 启用），默认仅对前三关均无标图发送缩略图，可随时关闭；内置单 IP 限流（上传 30 次/分、视觉 15 次/时）与每日熔断 200 次，无密钥或超限自动降级纯离线。
5. **版权素材来源台账与导出**：内置 SQLite 版权台账（`data/registry.db`），支持增删改查与 SHA-256 指纹绑定；一键导出配色 **Excel（`.xlsx`）** 与 **CSV（UTF-8 BOM）**，自动转义 `=` / `+` / `-` / `@` 防公式注入。

---

## 四、项目目录结构

```text
saig-25-aigc-compliance/
├── app.py                  # Flask Web 服务、限流防护、台账 CRUD 与 Excel/CSV 导出
├── audit.py                # 四关融合扫描主引擎（显式 OCR + 隐式 + 统计/Smaug + VLM）
├── media.py                # GB 45438-2025 七字段读写、C2PA 块解析与显式补标
├── credentials.py          # 官方 c2pa-python 独立子进程离线验签封装
├── pixel.py                # 8×8 亮度 DCT 抗压缩像素盲水印编解码与 CRC32 校验
├── detector.py             # Smaug ONNX 本地像素扩散指纹取证适配器
├── review.py               # 云端视觉法证复核与 SQLite 滑窗/日熔断限流器
├── engines.py              # Apple Vision / RapidOCR 跨平台 OCR 引擎调度
├── samples.py              # 20 张江岸文创自测样图生成脚本
├── static/                 # 原生 HTML/CSS/JS 前端工作台（index.html / app.js / style.css）
├── sample_dataset/         # 内置 20 张测试样图（显式/隐式/混合/干扰词/无标）与 manifest.json
├── deploy/                 # 生产部署模板（config.example / requirements.txt / systemd service）
├── docs/                   # 一页说明 PDF、Markdown 与 5 张高清截图
├── tests/                  # 自动化单元测试与浏览器冒烟脚本（pytest）
├── start.sh                # 一键启动脚本
├── CHANGELOG.md            # 版本变更记录
└── README.md               # 项目总说明
```

---

## 五、验收实测结果

- **自动化单测**：运行 `OCR_BACKEND=rapidocr python -m pytest -qs`，核心单测、C2PA 签名测试、四关升级与限流测试全绿通过（本机 66 passed / 云端全量 67/67 passed）。
- **20 样图实测**：显式检测 **20/20**（干扰词零误报）、隐式检测 **20/20**、逐图补标后 JPEG 75 压缩像素盲水印读回 **20/20**。
- **云端 Linux 真机实测**：公网 `/`、`/health`、`/scan`、`/write`、`/registry`、`/export/xlsx` 全 200，微信转手高逼真 AI 图实测准确预警，非 AI 平面图零误杀。


### 3. 模型与核心组件官方来源及引用链接

| 模型 / 组件 | 角色 | 官方来源与文档链接 |
| :--- | :--- | :--- |
| **OpenAI Codex** | 研发阶段主力工程实现与测试 | https://openai.com/codex/ |
| **Google Antigravity / Gemini** | 研发阶段多 Agent 编排与文档验收 | https://ai.google.dev/gemini-api/docs |
| **阿里云百炼（DashScope / Qwen）** | 运行时第 3 关可选视觉法证复核 | https://bailian.console.aliyun.com/ |
| **Smaug AI Image Detector（ONNX）** | 运行时第 3 关本地像素扩散指纹取证 | https://huggingface.co/models?search=Smaug-AI-Image-Detector |
| **RapidOCR** | 运行时第 1 关跨平台显式角标 OCR | https://github.com/RapidAI/RapidOCR |
| **c2pa-python** | 运行时第 2 关官方 C2PA 离线验签 | https://github.com/contentauth/c2pa-python |
| **《人工智能生成合成内容标识办法》** | 合规依据与 GB 45438-2025 七字段规范 | https://www.cac.gov.cn/ |
---

## 六、AI 协作研发说明（模型分工与占比）

### 1. 研发制作阶段模型分工（按工程产出工作量估算）

| 协作角色 / 模型 | 主要负责内容 | 估算占比 |
| :--- | :--- | :---: |
| **Codex（GPT-6.3-Astra）** | Flask 前后端主程序、7 区 OCR、GB 45438 七字段与 `c2pa-python` 验签、DCT 盲水印、Smaug+百炼四关引擎、台账导出、自动化测试与部署脚本 | **72%** |
| **Antigravity（Gemini 4）** | 多 Agent 方案拆解、双档模式与防误杀联调协调、云端收尾核验、一页 A4 PDF 与 GitHub 标准化发布 | **18%** |
| **人工（11 号选手）** | 合规红线与业务需求定义、真实微信转手 AI 图实测反馈、云服务器与 API 授权及最终验收把关 | **10%** |

> 注：以上占比按各阶段实际交付任务与工程工作量估算，总计 100%。

### 2. 系统运行时模型依赖

- **离线基础层（默认）**：Apple Vision（macOS）或 RapidOCR（Linux）+ 本地可选 `Smaug-AI-Image-Detector` ONNX 模型（173 MB，需单独下载放置于 `models/smaug_ai_detector.onnx`），零云端依赖即可完成第 1/2/2.5 关与本地统计检测。
- **联网法证增强层（可选）**：配置 `DASHSCOPE_API_KEY` / `VLM_API_KEY` 后，第 3 关调用阿里云百炼 **`qwen4-max`**（兼容 OpenAI 协议，可切换其他视觉模型；未配置或超限时自动退回纯离线结论）。

---

## 七、Git 版本管理与部署说明

- 本仓库采用标准 `main` 主干 + 语义化版本标签（SemVer，如 `v1.0.0`、`v1.0.1`）+ GitHub Releases 管理，完整迭代记录见 [CHANGELOG.md](CHANGELOG.md)。
- `deploy/` 下含空密钥配置模板 `config.example` 与 `systemd` 服务配置，公网使用 Waitress 运行 Flask，`.env` 权限设为 `0600`，严禁将密钥或运行态数据库提交至仓库。
