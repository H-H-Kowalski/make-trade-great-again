# 📈 Make Trade Great Again · KnotClaw 交易指挥中心

> 美股交易记录与每日复盘的可视化仪表盘，纯静态网页，通过 GitHub Pages 在线预览。

## 🌐 在线预览

**👉 [https://h-h-kowalski.github.io/make-trade-great-again/](https://h-h-kowalski.github.io/make-trade-great-again/)**

[![Deploy to GitHub Pages](https://github.com/H-H-Kowalski/make-trade-great-again/actions/workflows/deploy.yml/badge.svg)](https://github.com/H-H-Kowalski/make-trade-great-again/actions/workflows/deploy.yml)

## 📂 项目结构

| 文件 / 目录 | 说明 |
| --- | --- |
| `index.html` | GitHub Pages 入口，自动跳转到主仪表盘 |
| `main.html` | 交易总览仪表盘（资金曲线、持仓、板块等） |
| `summary.html` | 美股持仓汇总页 |
| `data.js` | 仪表盘数据源 |
| `reports/` | 每日交易日报存档（`index.html` 为日报中心，`manifest.json` 为索引） |
| `report_generator.py` | 日报生成脚本 |
| `update_homepage_data.py` | 首页数据更新脚本 |
| `content_radar.json` | 内容雷达数据 |

## 🚀 部署说明

本项目使用 **GitHub Actions 自动部署**到 GitHub Pages：

- 每次 `git push` 到 `main` 分支后，会自动构建并发布。
- 也可在 **Actions** 标签页手动触发（`Run workflow`）。

> 首次使用需在仓库 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。

## 🔄 日常更新

1. 新增 / 修改日报或数据文件（`reports/*.html`、`data.js` 等）。
2. 提交并推送：
   ```bash
   git add .
   git commit -m "更新交易日报"
   git push origin main
   ```
3. 等待 Actions 部署完成（约 1 分钟），刷新在线地址即可看到最新内容。
