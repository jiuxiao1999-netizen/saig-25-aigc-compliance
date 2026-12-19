# Changelog

All notable changes to **SAIG #25 · 墨以文化 AIGC 作品标识与版权自查工具** are documented in this file.

## [v1.1.0] - 2026-12-19
### Added
- **明暗主题切换**：新增浅色 / 深色主题一键切换按钮与 `localStorage` 偏好持久化，适配电脑端与手机端并严守页面 CSP 策略。
- **README 模型来源与引用链接**：补全研发阶段与运行阶段全部 AI 模型及核心开源组件的官方来源链接。

## [v1.0.2] - 2026-12-19
### Added
- 正式上线 HTTPS 二级域名 `https://aigc.wcy0926lzy.com`（Caddy 自动 TLS 证书），同步在 `app.py` 放行该域名 `TRUSTED_HOSTS` 与 `Origin` 白名单。

## [v1.0.1] - 2026-12-19
### Documentation & Release Management
- 标准化 `README.md`：首页嵌入 4 张核心功能界面截图、补充完整项目目录结构导航与实测验收数据。
- 新增「AI 协作研发说明」章节，透明披露开发制作阶段各 AI 模型分工占比及运行时模型依赖。
- 新增 `CHANGELOG.md`，规范 SemVer 版本标签并发布同步的 `v1.0.1` 公开交付包。

## [v1.0.0] - 2026-12-19
### Added
- 完成四关合规核验体系：第 1 关 7 区显式角标 OCR（Apple Vision / RapidOCR，普通模式命中早停）、第 2 关 GB 45438-2025 附录 E 七字段读写与官方 `c2pa-python 0.39.1` 离线验签、第 2.5 关仅追加补标与抗 JPEG 75 压缩 DCT 像素盲水印、第 3 关 Smaug 本地像素取证 + 百炼 `qwen4-max` 法证联动。
- 支持普通极速 / 增强深度双档模式、批量追加保留列表、单 IP 滑窗限流与北京时间日熔断 200 次。
- 完成 SQLite 版权素材来源台账管理、配色 Excel（`.xlsx`）与 UTF-8 BOM CSV 一键导出（含公式注入防护）。
- 内置 20 张江岸文创测试样图、5 张高清截图、1 页 A4 说明 PDF 及腾讯云独立公网部署（`http://159.75.230.199:8765`）。
